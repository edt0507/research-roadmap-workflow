from research_roadmap.config import Backend, PipelineConfig, Style
from research_roadmap.pipeline import ResearchRoadmapPipeline


def test_reference_limit_per_style_override():
    config = PipelineConfig(
        backend=Backend.MOCK,
        max_references_per_style=5,
        max_references_research=7,
        max_references_presentation=3,
    )
    pipeline = ResearchRoadmapPipeline(config=config)
    assert pipeline._reference_limit_for_style(Style.RESEARCH) == 7
    assert pipeline._reference_limit_for_style(Style.PRESENTATION) == 3


def test_reference_limit_per_style_fallback():
    config = PipelineConfig(
        backend=Backend.MOCK,
        max_references_per_style=4,
    )
    pipeline = ResearchRoadmapPipeline(config=config)
    assert pipeline._reference_limit_for_style(Style.RESEARCH) == 4
    assert pipeline._reference_limit_for_style(Style.PRESENTATION) == 4


def test_resolve_reference_dir_defaults_to_repo_previews():
    resolved = ResearchRoadmapPipeline._resolve_reference_dir(None)
    assert resolved is not None
    assert resolved.name == "previews"
    assert resolved.exists()
