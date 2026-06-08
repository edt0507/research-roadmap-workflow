from dataclasses import dataclass
from pathlib import Path

from ..config import Style


@dataclass
class ScoredReference:
    path: Path
    score: int


class ReferenceLibrary:
    IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}
    MIN_IMAGE_BYTES = 2048
    RESEARCH_KEYWORDS = {
        "research",
        "scientific",
        "academic",
        "paper",
        "journal",
        "科研",
        "学术",
        "论文",
    }
    PRESENTATION_KEYWORDS = {
        "presentation",
        "ppt",
        "slide",
        "executive",
        "pitch",
        "展示",
        "汇报",
        "演示",
    }

    def __init__(self, root: Path) -> None:
        self.root = root

    def select_by_style(self, style: Style, limit: int = 5, strict_style: bool = True) -> list[str]:
        if not self.root.exists():
            return []
        scored = self._rank(style)
        preferred = [x for x in scored if self._is_preferred_dir(x.path, style)]
        if strict_style:
            merged = preferred
        else:
            others = [x for x in scored if not self._is_preferred_dir(x.path, style)]
            merged = preferred + others
        return [str(item.path.resolve()) for item in merged[:limit]]

    def _rank(self, style: Style) -> list[ScoredReference]:
        records: list[ScoredReference] = []
        for path in self.root.rglob("*"):
            if not path.is_file():
                continue
            if path.suffix.lower() not in self.IMAGE_SUFFIXES:
                continue
            try:
                if path.stat().st_size < self.MIN_IMAGE_BYTES:
                    continue
            except OSError:
                continue
            score = self._score_path(path, style)
            records.append(ScoredReference(path=path, score=score))

        records.sort(key=lambda x: (x.score, x.path.name.lower()), reverse=True)
        return records

    def _score_path(self, path: Path, style: Style) -> int:
        tokens = self._tokens(path)
        research_hits = sum(1 for kw in self.RESEARCH_KEYWORDS if kw in tokens)
        presentation_hits = sum(1 for kw in self.PRESENTATION_KEYWORDS if kw in tokens)

        if style == Style.RESEARCH:
            primary = research_hits
            secondary = presentation_hits
        else:
            primary = presentation_hits
            secondary = research_hits

        score = primary * 10 - secondary * 3
        if self._is_preferred_dir(path, style):
            score += 20
        return score

    @staticmethod
    def _is_preferred_dir(path: Path, style: Style) -> bool:
        dir_names = {p.name.strip().lower() for p in [path.parent, *path.parents] if p.name}
        if style == Style.RESEARCH:
            return bool({"research", "科研", "academic"} & dir_names)
        return bool({"presentation", "ppt", "slides", "展示"} & dir_names)

    @staticmethod
    def _tokens(path: Path) -> set[str]:
        parent_name = path.parent.name if path.parent else ""
        grand_name = path.parent.parent.name if path.parent and path.parent.parent else ""
        token_source = " ".join([path.stem, parent_name, grand_name]).lower()
        normalized = (
            token_source.replace("-", " ")
            .replace("_", " ")
            .replace(".", " ")
            .replace("(", " ")
            .replace(")", " ")
        )
        return {x for x in normalized.split() if x}
