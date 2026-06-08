from research_roadmap.config import ComplexityMode, ComplexityVariants
from research_roadmap.models import AnalysisResult, RoadmapPlan, StageNode
from research_roadmap.pipeline import ResearchRoadmapPipeline


def test_agent_execution_profile_from_selection():
    selected = {
        "agents": {
            "content_analyzer": [],
            "logic_designer": [{"id": "x"}],
            "prompt_styler": [],
            "image_generator": [{"id": "x"}],
        }
    }
    profile = ResearchRoadmapPipeline._build_agent_execution_profile(selected)
    assert profile["content_analyzer"] is False
    assert profile["logic_designer"] is True
    assert profile["prompt_styler"] is False
    assert profile["image_generator"] is True


def test_resolve_complexity_modes_both():
    modes = ResearchRoadmapPipeline._resolve_complexity_modes(
        base_mode=ComplexityMode.AUTO,
        variants=ComplexityVariants.BOTH,
    )
    assert modes == [ComplexityMode.SIMPLIFIED, ComplexityMode.DETAILED]


def test_build_conclusion_payload():
    analysis = AnalysisResult(
        summary="s",
        feasible=True,
        feasibility_questions=["q1"],
        suggested_outline=["o1"],
    )
    plan = RoadmapPlan(
        theme="t",
        narrative="n",
        stages=[StageNode(stage_id="S1", name="A", objective="B")],
    )
    payload = ResearchRoadmapPipeline._build_conclusion_payload(analysis=analysis, plan=plan)
    assert payload["analysis"]["summary"] == "s"
    assert payload["plan"]["theme"] == "t"
