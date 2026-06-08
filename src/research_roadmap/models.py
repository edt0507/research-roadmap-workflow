from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from .config import Style


@dataclass
class SourceContent:
    source_path: Path
    title: str
    raw_text: str
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["source_path"] = str(self.source_path)
        return data


@dataclass
class AnalysisResult:
    summary: str
    feasible: bool
    feasibility_questions: list[str]
    suggested_outline: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class StageNode:
    stage_id: str
    name: str
    objective: str
    depends_on: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class RoadmapPlan:
    theme: str
    narrative: str
    stages: list[StageNode]

    def to_dict(self) -> dict[str, Any]:
        return {
            "theme": self.theme,
            "narrative": self.narrative,
            "stages": [s.to_dict() for s in self.stages],
        }


@dataclass
class StyledPrompt:
    style: Style
    prompt: str
    negative_prompt: str
    references: list[str]

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["style"] = self.style.value
        return data
