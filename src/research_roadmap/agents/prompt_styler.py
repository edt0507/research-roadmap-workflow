from dataclasses import dataclass

from ..config import ComplexityMode, PromptMode, Style
from ..models import RoadmapPlan, StyledPrompt


@dataclass
class PromptStylerAgent:
    def build(
        self,
        plan: RoadmapPlan,
        style: Style,
        references: list[str] | None = None,
        complexity_mode: ComplexityMode = ComplexityMode.AUTO,
        prompt_mode: PromptMode = PromptMode.MINIMAL,
    ) -> StyledPrompt:
        references = references or []
        edge_count = sum(len(s.depends_on) for s in plan.stages)
        stage_count = len(plan.stages)

        relation_lines: list[str] = []
        for stage in plan.stages:
            if stage.depends_on:
                for dep in stage.depends_on:
                    relation_lines.append(f"{dep} -> {stage.stage_id}")
            else:
                relation_lines.append(f"{stage.stage_id} is an entry stage")
        relation_text = "; ".join(relation_lines)
        stage_text = " | ".join([f"{s.stage_id}:{s.name}({s.objective})" for s in plan.stages])

        if style == Style.RESEARCH:
            base_style = "academic research roadmap"
            negative = "cartoon, cluttered text, tangled arrows, low readability"
        else:
            base_style = "clean PPT presentation roadmap"
            negative = "tiny text, tangled arrows, weak contrast, noisy layout"

        complexity_profile = self._complexity_profile(
            complexity_mode=complexity_mode,
            stage_count=stage_count,
            edge_count=edge_count,
            reference_count=len(references),
        )

        reference_hint = ""
        if references:
            reference_hint = f"Reference style images: {', '.join(references)}."

        if prompt_mode == PromptMode.MINIMAL:
            prompt = (
                f"Create a {base_style}. Theme: {plan.theme}. "
                f"Stages: {stage_text}. Relations: {relation_text}. "
                f"Complexity guidance: {complexity_profile}. "
                f"{reference_hint} "
                "Follow reference visual style first. Keep labels readable and flow clear."
            )
        else:
            prompt = (
                f"Generate a scientific roadmap image. Theme: {plan.theme}. Narrative: {plan.narrative}. "
                f"Stages: {stage_text}. Logic relations: {relation_text}. "
                f"Target style: {base_style}. "
                f"Complexity guidance: {complexity_profile}. "
                "If reference diagrams are overly complex, abstract them into a cleaner hierarchy instead of copying every branch. "
                "Keep one primary backbone flow and optional secondary branches. "
                "Use consistent arrow grammar: solid arrows for required dependencies, dashed arrows for optional or iterative links. "
                "Readability constraints: minimum medium-size labels, no overlapping text, avoid arrow crossings where possible, keep generous spacing. "
                f"{reference_hint} "
                "Use English stage IDs and concise bilingual captions only when needed."
            )

        return StyledPrompt(
            style=style,
            prompt=prompt,
            negative_prompt=negative,
            references=references,
        )

    @staticmethod
    def _complexity_profile(
        complexity_mode: ComplexityMode,
        stage_count: int,
        edge_count: int,
        reference_count: int,
    ) -> str:
        is_dense = stage_count > 6 or edge_count > 7 or reference_count > 4
        if complexity_mode == ComplexityMode.SIMPLIFIED:
            return (
                "simplified mode: compress to 4-6 core stages, group minor steps as subnotes, "
                "keep <= 8 major arrows, prioritize clarity over completeness"
            )
        if complexity_mode == ComplexityMode.DETAILED:
            return (
                "detailed mode: keep up to 9 stages and richer branch details, "
                "while preserving clean layout and non-overlapping labels"
            )
        if is_dense:
            return (
                "auto-detected dense structure: simplify to 5-7 main stages, "
                "limit to <= 10 major arrows, summarize deep branches into grouped modules"
            )
        return (
            "auto mode balanced: preserve full logic with moderate detail, "
            "target 5-8 stages and clear directional dependencies"
        )
