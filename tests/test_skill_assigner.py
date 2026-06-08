from pathlib import Path

from research_roadmap.config import Style
from research_roadmap.skills import AgentSkillAssigner


def test_skill_assigner_generates_agent_recommendations():
    config_path = Path("configs/agent_skill_assignments.github.json")
    assigner = AgentSkillAssigner(config_path=config_path)
    result = assigner.recommend(
        input_path=Path("deck.pptx"),
        styles=[Style.PRESENTATION],
        max_skills_per_agent=2,
    )
    assert "agents" in result
    assert "prompt_styler" in result["agents"]
    assert len(result["agents"]["prompt_styler"]) <= 2
    top_input_loader = result["agents"]["input_loader"][0]
    assert "skill_url" in top_input_loader
    assert "usage_mode" in top_input_loader
