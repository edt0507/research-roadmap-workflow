from dataclasses import dataclass
from typing import Any

from ..models import AnalysisResult, RoadmapPlan


@dataclass
class ApprovalGateAgent:
    auto_approve: bool = False

    def review(self, analysis: AnalysisResult) -> tuple[bool, AnalysisResult]:
        if self.auto_approve:
            return True, analysis

        current = analysis
        while True:
            self._show_analysis(current)
            value = input("\nChoose: approve(a) / edit(e) / reject(r): ").strip().lower()
            if value in {"a", "approve", "y", "yes"}:
                return True, current
            if value in {"r", "reject", "n", "no"}:
                return False, current
            if value in {"e", "edit"}:
                current = self._edit_analysis(current)
                continue
            print("Please type a / e / r.")

    def review_skill_assignments(self, assignments: dict[str, Any]) -> tuple[bool, dict[str, Any]]:
        if self.auto_approve:
            return True, assignments

        current = assignments
        while True:
            self._show_skill_assignments(current)
            value = input("\nSkill selection: accept(a) / edit(e) / reject(r): ").strip().lower()
            if value in {"a", "approve", "y", "yes"}:
                return True, current
            if value in {"r", "reject", "n", "no"}:
                return False, current
            if value in {"e", "edit"}:
                current = self._edit_skill_assignments(current)
                continue
            print("Please type a / e / r.")

    def review_conclusion(self, analysis: AnalysisResult, plan: RoadmapPlan) -> bool:
        if self.auto_approve:
            return True

        while True:
            self._show_conclusion(analysis, plan)
            value = input("\nConfirm and proceed to image generation? approve(a) / reject(r): ").strip().lower()
            if value in {"a", "approve", "y", "yes"}:
                return True
            if value in {"r", "reject", "n", "no"}:
                return False
            print("Please type a / r.")

    @staticmethod
    def _show_analysis(analysis: AnalysisResult) -> None:
        print("\n=== Analysis Summary ===")
        print(analysis.summary)
        print("\n=== Feasibility Questions ===")
        for idx, question in enumerate(analysis.feasibility_questions, start=1):
            print(f"{idx}. {question}")
        print("\n=== Suggested Outline ===")
        for idx, item in enumerate(analysis.suggested_outline, start=1):
            print(f"{idx}. {item}")

    @staticmethod
    def _edit_analysis(analysis: AnalysisResult) -> AnalysisResult:
        print("\nEdit mode (press Enter to keep original values)")
        summary = input("New summary: ").strip()
        questions_text = input("New feasibility_questions (split by |): ").strip()
        outline_text = input("New suggested_outline (split by |): ").strip()
        feasible_text = input("Feasible? (true/false): ").strip().lower()

        summary_value = summary if summary else analysis.summary
        questions_value = (
            [x.strip() for x in questions_text.split("|") if x.strip()]
            if questions_text
            else analysis.feasibility_questions
        )
        outline_value = (
            [x.strip() for x in outline_text.split("|") if x.strip()]
            if outline_text
            else analysis.suggested_outline
        )

        feasible_value = analysis.feasible
        if feasible_text in {"true", "t", "1", "yes", "y"}:
            feasible_value = True
        elif feasible_text in {"false", "f", "0", "no", "n"}:
            feasible_value = False

        return AnalysisResult(
            summary=summary_value,
            feasible=feasible_value,
            feasibility_questions=questions_value,
            suggested_outline=outline_value,
        )

    @staticmethod
    def _show_skill_assignments(assignments: dict[str, Any]) -> None:
        print("\n=== Agent Skill Recommendations ===")
        agents = assignments.get("agents", {})
        if not isinstance(agents, dict) or not agents:
            print("No skill recommendations available.")
            return
        for agent_name, skills in agents.items():
            print(f"\n[{agent_name}]")
            if not skills:
                print("  - (none)")
                continue
            for index, skill in enumerate(skills, start=1):
                skill_name = str(skill.get("skill_name", "unknown"))
                provider = str(skill.get("provider", "unknown"))
                score = skill.get("rank_score", skill.get("fit_score", "n/a"))
                usage_mode = str(skill.get("usage_mode", "unknown"))
                print(f"  {index}. {skill_name} | provider={provider} | score={score} | mode={usage_mode}")

    @staticmethod
    def _edit_skill_assignments(assignments: dict[str, Any]) -> dict[str, Any]:
        agents = assignments.get("agents", {})
        if not isinstance(agents, dict):
            return assignments

        updated = dict(assignments)
        updated_agents: dict[str, list[dict[str, Any]]] = {}

        print("\nSkill edit mode")
        print("Type index list to keep, for example: 1,3")
        print("Press Enter to keep all. Type none to disable all skills for that agent.")

        for agent_name, skills in agents.items():
            if not isinstance(skills, list) or not skills:
                updated_agents[agent_name] = []
                continue

            raw = input(f"{agent_name} enabled indexes: ").strip().lower()
            if raw == "":
                updated_agents[agent_name] = skills
                continue
            if raw in {"none", "0", "no"}:
                updated_agents[agent_name] = []
                continue

            keep_indexes = ApprovalGateAgent._parse_index_list(raw, upper=len(skills))
            if not keep_indexes:
                print(f"{agent_name} invalid input, keep all by default.")
                updated_agents[agent_name] = skills
                continue

            selected = [skills[i - 1] for i in keep_indexes]
            updated_agents[agent_name] = selected

        updated["agents"] = updated_agents
        return updated

    @staticmethod
    def _show_conclusion(analysis: AnalysisResult, plan: RoadmapPlan) -> None:
        print("\n=== Final Text Conclusion For Confirmation ===")
        print("\n[Summary]")
        print(analysis.summary)
        print("\n[Outline]")
        for idx, item in enumerate(analysis.suggested_outline, start=1):
            print(f"{idx}. {item}")
        print("\n[Roadmap Theme]")
        print(plan.theme)
        print("\n[Roadmap Narrative]")
        print(plan.narrative)
        print("\n[Planned Stages]")
        for stage in plan.stages:
            deps = ", ".join(stage.depends_on) if stage.depends_on else "entry"
            print(f"- {stage.stage_id} | {stage.name} | depends_on: {deps}")

    @staticmethod
    def _parse_index_list(text: str, upper: int) -> list[int]:
        parts = [x.strip() for x in text.split(",") if x.strip()]
        values: list[int] = []
        for part in parts:
            if not part.isdigit():
                continue
            value = int(part)
            if 1 <= value <= upper and value not in values:
                values.append(value)
        return values
