from research_roadmap.agents.prompt_styler import PromptStylerAgent
from research_roadmap.config import ComplexityMode, PromptMode, Style
from research_roadmap.models import RoadmapPlan, StageNode


def _sample_plan(stage_count: int = 4) -> RoadmapPlan:
    stages: list[StageNode] = []
    for i in range(stage_count):
        sid = f"S{i + 1}"
        depends = [f"S{i}"] if i > 0 else []
        stages.append(
            StageNode(
                stage_id=sid,
                name=f"Stage {i + 1}",
                objective="Objective",
                depends_on=depends,
            )
        )
    return RoadmapPlan(theme="T", narrative="N", stages=stages)


def test_prompt_styler_simplified_mode():
    agent = PromptStylerAgent()
    out = agent.build(
        plan=_sample_plan(8),
        style=Style.RESEARCH,
        references=["a.png", "b.png"],
        complexity_mode=ComplexityMode.SIMPLIFIED,
        prompt_mode=PromptMode.FULL,
    )
    assert "simplified mode" in out.prompt
    assert "compress to 4-6 core stages" in out.prompt


def test_prompt_styler_auto_dense_mode():
    agent = PromptStylerAgent()
    out = agent.build(
        plan=_sample_plan(8),
        style=Style.PRESENTATION,
        references=["a.png", "b.png", "c.png", "d.png", "e.png"],
        complexity_mode=ComplexityMode.AUTO,
        prompt_mode=PromptMode.FULL,
    )
    assert "auto-detected dense structure" in out.prompt


def test_prompt_styler_minimal_mode():
    agent = PromptStylerAgent()
    out = agent.build(
        plan=_sample_plan(4),
        style=Style.PRESENTATION,
        references=["a.png"],
        prompt_mode=PromptMode.MINIMAL,
    )
    assert "Follow reference visual style first." in out.prompt
