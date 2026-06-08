import json
from pathlib import Path

from research_roadmap.config import Backend, PipelineConfig, Style
from research_roadmap.routing import default_model_routing, load_model_routing


def test_default_model_routing():
    config = PipelineConfig(
        backend=Backend.MOCK,
        text_model="text-a",
        image_model="image-a",
    )
    routing = default_model_routing(config)
    assert routing.analysis.model == "text-a"
    assert routing.logic.model == "text-a"
    assert routing.image.model == "image-a"


def test_load_model_routing(tmp_path: Path):
    path = tmp_path / "routing.json"
    path.write_text(
        json.dumps(
            {
                "stages": {
                    "analysis": {"backend": "openai", "model": "gpt-4.1-mini"},
                    "logic": {"backend": "mock", "model": "logic-mock"},
                    "image": {
                        "backend": "openai",
                        "model": "gpt-image-1",
                        "style_models": {"research": "img-r", "presentation": "img-p"},
                    },
                }
            }
        ),
        encoding="utf-8",
    )
    config = PipelineConfig(
        backend=Backend.MOCK,
        text_model="fallback-text",
        image_model="fallback-image",
        routing_config_path=path,
    )
    routing = load_model_routing(config)
    assert routing.analysis.backend == Backend.OPENAI
    assert routing.analysis.model == "gpt-4.1-mini"
    assert routing.logic.backend == Backend.MOCK
    assert routing.logic.model == "logic-mock"
    assert routing.image.resolve_model(Style.RESEARCH) == "img-r"
    assert routing.image.resolve_model(Style.PRESENTATION) == "img-p"
