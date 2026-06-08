import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .config import Backend, PipelineConfig, Style


@dataclass
class TextStageRoute:
    backend: Backend
    model: str


@dataclass
class ImageStageRoute:
    backend: Backend
    model: str
    style_models: dict[Style, str] = field(default_factory=dict)

    def resolve_model(self, style: Style) -> str:
        return self.style_models.get(style, self.model)


@dataclass
class ModelRouting:
    analysis: TextStageRoute
    logic: TextStageRoute
    image: ImageStageRoute


def default_model_routing(config: PipelineConfig) -> ModelRouting:
    return ModelRouting(
        analysis=TextStageRoute(backend=config.backend, model=config.text_model),
        logic=TextStageRoute(backend=config.backend, model=config.text_model),
        image=ImageStageRoute(backend=config.backend, model=config.image_model),
    )


def load_model_routing(config: PipelineConfig) -> ModelRouting:
    routing = default_model_routing(config)
    if not config.routing_config_path:
        return routing

    path = config.routing_config_path
    if not path.exists():
        raise FileNotFoundError(f"Routing config not found: {path}")

    raw = json.loads(path.read_text(encoding="utf-8"))
    stage_root = raw.get("stages", raw)
    routing.analysis = _parse_text_route(stage_root.get("analysis"), routing.analysis)
    routing.logic = _parse_text_route(stage_root.get("logic"), routing.logic)
    routing.image = _parse_image_route(stage_root.get("image"), routing.image)
    return routing


def _parse_backend(value: Any, default: Backend) -> Backend:
    if value is None:
        return default
    if not isinstance(value, str):
        return default
    text = value.strip().lower()
    if text == Backend.OPENAI.value:
        return Backend.OPENAI
    if text == Backend.CODEX.value:
        return Backend.CODEX
    if text == Backend.MOCK.value:
        return Backend.MOCK
    return default


def _parse_text_route(raw: Any, default: TextStageRoute) -> TextStageRoute:
    if not isinstance(raw, dict):
        return default
    backend = _parse_backend(raw.get("backend"), default.backend)
    model = str(raw.get("model", default.model)).strip() or default.model
    return TextStageRoute(backend=backend, model=model)


def _parse_image_route(raw: Any, default: ImageStageRoute) -> ImageStageRoute:
    if not isinstance(raw, dict):
        return default
    backend = _parse_backend(raw.get("backend"), default.backend)
    model = str(raw.get("model", default.model)).strip() or default.model

    style_models: dict[Style, str] = {}
    raw_style_models = raw.get("style_models")
    if isinstance(raw_style_models, dict):
        for key, value in raw_style_models.items():
            if not isinstance(value, str):
                continue
            model_name = value.strip()
            if not model_name:
                continue
            key_text = str(key).strip().lower()
            if key_text == Style.RESEARCH.value:
                style_models[Style.RESEARCH] = model_name
            elif key_text == Style.PRESENTATION.value:
                style_models[Style.PRESENTATION] = model_name

    return ImageStageRoute(backend=backend, model=model, style_models=style_models)
