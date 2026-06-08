from research_roadmap.agents.approval_gate import ApprovalGateAgent
from research_roadmap.models import AnalysisResult, RoadmapPlan, StageNode


def test_parse_index_list():
    parsed = ApprovalGateAgent._parse_index_list("1, 2, 9,2,a", upper=3)
    assert parsed == [1, 2]


def test_review_conclusion_auto_approve():
    gate = ApprovalGateAgent(auto_approve=True)
    analysis = AnalysisResult(
        summary="ok",
        feasible=True,
        feasibility_questions=["q1"],
        suggested_outline=["o1"],
    )
    plan = RoadmapPlan(
        theme="t",
        narrative="n",
        stages=[StageNode(stage_id="S1", name="A", objective="B")],
    )
    assert gate.review_conclusion(analysis, plan) is True
