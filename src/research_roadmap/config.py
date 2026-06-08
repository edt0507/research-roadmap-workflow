from dataclasses import dataclass
from enum import Enum
from pathlib import Path


class Backend(str, Enum):
    MOCK = "mock"
    OPENAI = "openai"
    CODEX = "codex"


class Style(str, Enum):
    RESEARCH = "research"
    PRESENTATION = "presentation"


class ComplexityMode(str, Enum):
    AUTO = "auto"
    SIMPLIFIED = "simplified"
    DETAILED = "detailed"


class PromptMode(str, Enum):
    MINIMAL = "minimal"
    FULL = "full"


class ComplexityVariants(str, Enum):
    SINGLE = "single"
    BOTH = "both"


@dataclass
class PipelineConfig:
    backend: Backend = Backend.MOCK
    text_model: str = "gpt-4.1-mini"
    image_model: str = "gpt-image-1"
    codex_exec_timeout_sec: int = 420
    output_dir: Path = Path("outputs")
    routing_config_path: Path | None = None
    skills_config_path: Path | None = None
    max_skills_per_agent: int = 3
    max_references_per_style: int = 5
    max_references_research: int | None = None
    max_references_presentation: int | None = None
    strict_style_references: bool = True
    complexity_mode: ComplexityMode = ComplexityMode.AUTO
    complexity_variants: ComplexityVariants = ComplexityVariants.BOTH
    prompt_mode: PromptMode = PromptMode.MINIMAL
    auto_approve: bool = False
    generate_image: bool = False
