import json
from dataclasses import dataclass
from pathlib import Path

from .agents import (
    ApprovalGateAgent,
    ContentAnalyzerAgent,
    ImageGeneratorAgent,
    LogicDesignerAgent,
    PromptStylerAgent,
)
from .config import ComplexityMode, ComplexityVariants, PipelineConfig, PromptMode, Style
from .models import AnalysisResult, RoadmapPlan, StageNode
from .io import ReferenceLibrary, load_source
from .llm import build_llm_client
from .routing import ModelRouting, load_model_routing
from .skills import AgentSkillAssigner
from .utils import timestamp_string


@dataclass
class ResearchRoadmapPipeline:
    config: PipelineConfig

    def run(
        self,
        input_path: Path,
        style_mode: str = "both",
        slide_index: int | None = None,
        reference_dir: Path | None = None,
    ) -> dict[str, str]:
        run_dir = self.config.output_dir / timestamp_string()
        run_dir.mkdir(parents=True, exist_ok=True)

        routing = load_model_routing(self.config)
        analyzer = ContentAnalyzerAgent(
            llm=build_llm_client(
                routing.analysis.backend,
                routing.analysis.model,
                codex_exec_timeout_sec=self.config.codex_exec_timeout_sec,
            )
        )
        gate = ApprovalGateAgent(auto_approve=self.config.auto_approve)
        logic = LogicDesignerAgent(
            llm=build_llm_client(
                routing.logic.backend,
                routing.logic.model,
                codex_exec_timeout_sec=self.config.codex_exec_timeout_sec,
            )
        )
        styler = PromptStylerAgent()
        image_gen = ImageGeneratorAgent(
            backend=routing.image.backend,
            image_model=routing.image.model,
            codex_exec_timeout_sec=self.config.codex_exec_timeout_sec,
        )

        content = load_source(input_path, slide_index=slide_index)
        agent_execution = self._default_agent_execution()
        execution_path = run_dir / "agent_execution_profile.json"
        self._write_json(execution_path, agent_execution)

        analysis = analyzer.run(content)
        self._write_json(run_dir / "analysis.json", analysis.to_dict())

        approved, analysis = gate.review(analysis)
        self._write_json(run_dir / "analysis_approved.json", analysis.to_dict())

        if not analysis.feasible:
            raise RuntimeError("Analysis marked as infeasible after review. Pipeline stopped.")

        if not approved:
            raise RuntimeError("User rejected the feasibility result. Pipeline stopped.")

        plan = logic.run(analysis)
        self._write_json(run_dir / "roadmap_plan.json", plan.to_dict())

        requested_styles = self._resolve_styles(style_mode)
        complexity_modes = self._resolve_complexity_modes(
            base_mode=self.config.complexity_mode,
            variants=self.config.complexity_variants,
        )
        results: dict[str, str] = {
            "analysis": str(run_dir / "analysis.json"),
            "analysis_approved": str(run_dir / "analysis_approved.json"),
            "plan": str(run_dir / "roadmap_plan.json"),
            "model_routing": str(run_dir / "model_routing.json"),
            "agent_execution_profile": str(execution_path),
        }
        self._write_json(run_dir / "model_routing.json", self._routing_to_dict(routing))

        reference_selection = self._collect_references_by_style(reference_dir, requested_styles)
        self._write_json(run_dir / "reference_selection.json", reference_selection)
        results["reference_selection"] = str(run_dir / "reference_selection.json")

        skills_config = self._resolve_skills_config_path()
        if skills_config and skills_config.exists():
            assigner = AgentSkillAssigner(config_path=skills_config)
            skill_assignments = assigner.recommend(
                input_path=input_path,
                styles=requested_styles,
                max_skills_per_agent=self.config.max_skills_per_agent,
            )
            skill_path = run_dir / "agent_skill_assignments.json"
            self._write_json(skill_path, skill_assignments)
            results["agent_skill_assignments"] = str(skill_path)
            skills_approved, selected_assignments = gate.review_skill_assignments(skill_assignments)
            if not skills_approved:
                raise RuntimeError("User rejected skill assignments. Pipeline stopped.")
            selected_path = run_dir / "agent_skill_assignments_selected.json"
            self._write_json(selected_path, selected_assignments)
            results["agent_skill_assignments_selected"] = str(selected_path)
            agent_execution = self._build_agent_execution_profile(selected_assignments)
            self._write_json(execution_path, agent_execution)

            if not agent_execution.get("content_analyzer", True):
                analysis = self._fallback_analysis(content.raw_text)
                self._write_json(run_dir / "analysis_approved.json", analysis.to_dict())
            if not agent_execution.get("logic_designer", True):
                plan = self._fallback_plan(analysis)
                self._write_json(run_dir / "roadmap_plan.json", plan.to_dict())

        conclusion_payload = self._build_conclusion_payload(analysis=analysis, plan=plan)
        conclusion_path = run_dir / "text_conclusion_for_confirmation.json"
        self._write_json(conclusion_path, conclusion_payload)
        results["text_conclusion_for_confirmation"] = str(conclusion_path)

        conclusion_approved = gate.review_conclusion(analysis, plan)
        confirmation_path = run_dir / "text_conclusion_confirmation.json"
        self._write_json(
            confirmation_path,
            {
                "approved": conclusion_approved,
                "message": "approved: continue to prompt/image generation"
                if conclusion_approved
                else "rejected: stop before image generation",
            },
        )
        results["text_conclusion_confirmation"] = str(confirmation_path)
        if not conclusion_approved:
            raise RuntimeError("User rejected text conclusion. Pipeline stopped before image generation.")

        for style in requested_styles:
            for complexity_mode in complexity_modes:
                prompt_mode = self.config.prompt_mode
                if not agent_execution.get("prompt_styler", True):
                    prompt_mode = PromptMode.MINIMAL
                styled_prompt = styler.build(
                    plan=plan,
                    style=style,
                    references=reference_selection.get(style.value, []),
                    complexity_mode=complexity_mode,
                    prompt_mode=prompt_mode,
                )

                suffix = (
                    style.value
                    if len(complexity_modes) == 1
                    else f"{style.value}_{complexity_mode.value}"
                )
                prompt_path = run_dir / f"prompts_{suffix}.json"
                self._write_json(prompt_path, styled_prompt.to_dict())
                results[f"prompt_{suffix}"] = str(prompt_path)

                if self.config.generate_image:
                    if not agent_execution.get("image_generator", True):
                        skipped_path = run_dir / f"image_{suffix}_skipped.txt"
                        skipped_path.write_text(
                            "image_generator skill disabled by user selection; image generation skipped.",
                            encoding="utf-8",
                        )
                        results[f"image_{suffix}_skipped"] = str(skipped_path)
                        continue
                    image_path = run_dir / f"roadmap_{suffix}.png"
                    try:
                        image_out = image_gen.generate(
                            styled_prompt.prompt,
                            image_path,
                            image_model=routing.image.resolve_model(style),
                            references=styled_prompt.references,
                        )
                        results[f"image_{suffix}"] = str(image_out)
                    except Exception as exc:
                        error_path = run_dir / f"image_{suffix}_error.json"
                        self._write_json(
                            error_path,
                            {
                                "stage": "image_generation",
                                "style": style.value,
                                "complexity_mode": complexity_mode.value,
                                "model": routing.image.resolve_model(style),
                                "error_type": type(exc).__name__,
                                "error": str(exc),
                            },
                        )
                        prompt_fallback = run_dir / f"image_{suffix}_fallback.prompt.txt"
                        prompt_fallback.write_text(styled_prompt.prompt, encoding="utf-8")
                        results[f"image_{suffix}_error"] = str(error_path)
                        results[f"image_{suffix}_fallback_prompt"] = str(prompt_fallback)

        return results

    def _resolve_skills_config_path(self) -> Path | None:
        if self.config.skills_config_path:
            return self.config.skills_config_path
        default_path = Path("configs") / "agent_skill_assignments.github.json"
        if default_path.exists():
            return default_path
        return None

    @staticmethod
    def _resolve_styles(style_mode: str) -> list[Style]:
        mode = style_mode.strip().lower()
        if mode == "both":
            return [Style.RESEARCH, Style.PRESENTATION]
        if mode == Style.RESEARCH.value:
            return [Style.RESEARCH]
        if mode == Style.PRESENTATION.value:
            return [Style.PRESENTATION]
        raise ValueError("style must be one of: research, presentation, both")

    @staticmethod
    def _resolve_complexity_modes(
        base_mode: ComplexityMode,
        variants: ComplexityVariants,
    ) -> list[ComplexityMode]:
        if variants == ComplexityVariants.BOTH:
            return [ComplexityMode.SIMPLIFIED, ComplexityMode.DETAILED]
        return [base_mode]

    def _collect_references_by_style(
        self,
        reference_dir: Path | None,
        styles: list[Style],
    ) -> dict[str, list[str]]:
        library_root = self._resolve_reference_dir(reference_dir)
        if not library_root or not library_root.exists():
            return {style.value: [] for style in styles}
        library = ReferenceLibrary(library_root)
        return {
            style.value: library.select_by_style(
                style=style,
                limit=self._reference_limit_for_style(style),
                strict_style=self.config.strict_style_references,
            )
            for style in styles
        }

    @staticmethod
    def _resolve_reference_dir(reference_dir: Path | None) -> Path | None:
        if reference_dir and reference_dir.exists():
            return reference_dir
        default_dir = Path(__file__).resolve().parents[2] / "assets" / "previews"
        if default_dir.exists():
            return default_dir
        return reference_dir

    def _reference_limit_for_style(self, style: Style) -> int:
        if style == Style.RESEARCH and self.config.max_references_research is not None:
            return self.config.max_references_research
        if style == Style.PRESENTATION and self.config.max_references_presentation is not None:
            return self.config.max_references_presentation
        return self.config.max_references_per_style

    @staticmethod
    def _default_agent_execution() -> dict[str, bool]:
        return {
            "input_loader": True,
            "content_analyzer": True,
            "approval_gate": True,
            "logic_designer": True,
            "prompt_styler": True,
            "image_generator": True,
        }

    @staticmethod
    def _build_agent_execution_profile(selected_assignments: dict) -> dict[str, bool]:
        agents = selected_assignments.get("agents", {})
        profile = ResearchRoadmapPipeline._default_agent_execution()
        if not isinstance(agents, dict):
            return profile
        for key in profile:
            values = agents.get(key, [])
            profile[key] = isinstance(values, list) and len(values) > 0
        return profile

    @staticmethod
    def _fallback_analysis(raw_text: str) -> AnalysisResult:
        trimmed = " ".join(raw_text.split())
        summary = trimmed[:500] + ("..." if len(trimmed) > 500 else "")
        return AnalysisResult(
            summary=summary or "Fallback summary: insufficient content.",
            feasible=True,
            feasibility_questions=[
                "Do you need month-based milestones?",
                "Is the target audience reviewers or executive stakeholders?",
            ],
            suggested_outline=[
                "Problem definition",
                "Method design",
                "Iteration and validation",
                "Deliverables",
            ],
        )

    @staticmethod
    def _fallback_plan(analysis: AnalysisResult) -> RoadmapPlan:
        stages: list[StageNode] = []
        outline = analysis.suggested_outline or [
            "Problem definition",
            "Method design",
            "Experiment iteration",
            "Validation and delivery",
        ]
        for idx, title in enumerate(outline[:8], start=1):
            sid = f"S{idx}"
            depends = [f"S{idx - 1}"] if idx > 1 else []
            stages.append(
                StageNode(
                    stage_id=sid,
                    name=title,
                    objective=f"Complete core tasks for {title}.",
                    depends_on=depends,
                )
            )
        return RoadmapPlan(
            theme="Fallback roadmap",
            narrative="Linear fallback plan generated from approved outline.",
            stages=stages,
        )

    @staticmethod
    def _routing_to_dict(routing: ModelRouting) -> dict:
        return {
            "analysis": {
                "backend": routing.analysis.backend.value,
                "model": routing.analysis.model,
            },
            "logic": {
                "backend": routing.logic.backend.value,
                "model": routing.logic.model,
            },
            "image": {
                "backend": routing.image.backend.value,
                "model": routing.image.model,
                "style_models": {k.value: v for k, v in routing.image.style_models.items()},
            },
        }

    @staticmethod
    def _build_conclusion_payload(analysis: AnalysisResult, plan: RoadmapPlan) -> dict:
        return {
            "analysis": analysis.to_dict(),
            "plan": plan.to_dict(),
        }

    @staticmethod
    def _write_json(path: Path, payload: dict) -> None:
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
