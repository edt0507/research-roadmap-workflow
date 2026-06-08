import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..config import Style


@dataclass
class SkillCandidate:
    id: str
    provider: str
    repo: str
    skill_name: str
    skill_url: str
    license: str
    usage_mode: str
    fit_score: int
    tags: list[str]
    reason: str
    compliance_note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "provider": self.provider,
            "repo": self.repo,
            "skill_name": self.skill_name,
            "skill_url": self.skill_url,
            "license": self.license,
            "usage_mode": self.usage_mode,
            "fit_score": self.fit_score,
            "tags": self.tags,
            "reason": self.reason,
            "compliance_note": self.compliance_note,
        }


@dataclass
class AgentSkillAssigner:
    config_path: Path

    def recommend(
        self,
        input_path: Path,
        styles: list[Style],
        max_skills_per_agent: int = 3,
    ) -> dict[str, Any]:
        raw = json.loads(self.config_path.read_text(encoding="utf-8"))
        catalog = self._load_catalog(raw.get("skills", []))
        mapping = raw.get("agent_mapping", {})
        source_meta = {
            "generated_at": raw.get("generated_at", ""),
            "sources": raw.get("sources", []),
        }

        agents_output: dict[str, list[dict[str, Any]]] = {}
        for agent_name, skill_ids in mapping.items():
            candidates = [catalog[x] for x in skill_ids if x in catalog]
            scored = [self._score_candidate(c, input_path, styles) for c in candidates]
            scored.sort(key=lambda x: x["rank_score"], reverse=True)
            agents_output[agent_name] = scored[: max(0, max_skills_per_agent)]

        return {
            "metadata": source_meta,
            "input_suffix": input_path.suffix.lower(),
            "styles": [s.value for s in styles],
            "agents": agents_output,
        }

    @staticmethod
    def _load_catalog(raw_skills: list[dict[str, Any]]) -> dict[str, SkillCandidate]:
        catalog: dict[str, SkillCandidate] = {}
        for item in raw_skills:
            sid = str(item.get("id", "")).strip()
            if not sid:
                continue
            catalog[sid] = SkillCandidate(
                id=sid,
                provider=str(item.get("provider", "")).strip(),
                repo=str(item.get("repo", "")).strip(),
                skill_name=str(item.get("skill_name", "")).strip(),
                skill_url=str(item.get("skill_url", "")).strip(),
                license=str(item.get("license", "")).strip(),
                usage_mode=str(item.get("usage_mode", "")).strip(),
                fit_score=int(item.get("fit_score", 0)),
                tags=[str(x).strip() for x in item.get("tags", []) if str(x).strip()],
                reason=str(item.get("reason", "")).strip(),
                compliance_note=str(item.get("compliance_note", "")).strip(),
            )
        return catalog

    @staticmethod
    def _score_candidate(
        candidate: SkillCandidate,
        input_path: Path,
        styles: list[Style],
    ) -> dict[str, Any]:
        score = candidate.fit_score
        suffix = input_path.suffix.lower()
        style_values = {x.value for x in styles}
        tags = set(candidate.tags)

        if suffix == ".pptx" and ("pptx" in tags or "slide-extraction" in tags):
            score += 12
        if suffix == ".docx" and "docx" in tags:
            score += 12
        if suffix == ".pdf" and "pdf" in tags:
            score += 12

        if Style.PRESENTATION.value in style_values and (
            "presentation-design" in tags or "theme" in tags
        ):
            score += 8
        if Style.RESEARCH.value in style_values and "research-summary-input" in tags:
            score += 8

        if candidate.usage_mode == "link_only_review":
            # Keep proprietary skills visible but slightly deprioritized for direct integration.
            score -= 5

        record = candidate.to_dict()
        record["rank_score"] = score
        return record
