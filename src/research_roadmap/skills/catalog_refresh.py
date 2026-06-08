import argparse
import json
import re
import time
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen


GITHUB_API = "https://api.github.com/repos/{repo}/contents/{path}"
RAW_BASE = "https://raw.githubusercontent.com/{repo}/main/{path}"
HTML_BASE = "https://github.com/{repo}/blob/main/{path}"
USER_AGENT = "research-roadmap-workflow/0.1"


@dataclass(frozen=True)
class SkillTarget:
    id: str
    repo: str
    path: str
    fit_score: int
    tags: list[str]
    reason: str


SKILL_TARGETS: list[SkillTarget] = [
    SkillTarget(
        id="openai-pdf",
        repo="openai/skills",
        path="skills/.curated/pdf",
        fit_score=92,
        tags=["document-parsing", "layout-review", "pdf", "research-summary-input"],
        reason="Useful for robust document ingestion and layout-aware extraction.",
    ),
    SkillTarget(
        id="openai-define-goal",
        repo="openai/skills",
        path="skills/.curated/define-goal",
        fit_score=90,
        tags=["goal-definition", "approval-gate", "acceptance-criteria"],
        reason="Directly matches feasibility confirmation and success-criteria clarification.",
    ),
    SkillTarget(
        id="openai-imagegen",
        repo="openai/skills",
        path="skills/.system/imagegen",
        fit_score=95,
        tags=["image-generation", "style-transfer", "reference-image", "raster-output"],
        reason="Best match for prompt-to-image generation with reference-aware workflows.",
    ),
    SkillTarget(
        id="anthropic-pptx",
        repo="anthropics/skills",
        path="skills/pptx",
        fit_score=88,
        tags=["pptx", "slide-extraction", "presentation-design"],
        reason="Very strong PPTX parsing and slide-quality workflow reference.",
    ),
    SkillTarget(
        id="anthropic-docx",
        repo="anthropics/skills",
        path="skills/docx",
        fit_score=84,
        tags=["docx", "document-editing", "text-extraction"],
        reason="Practical DOCX handling patterns for enterprise-style documents.",
    ),
    SkillTarget(
        id="anthropic-theme-factory",
        repo="anthropics/skills",
        path="skills/theme-factory",
        fit_score=80,
        tags=["theme", "presentation-design", "style-system"],
        reason="Helpful theme selection framework for presentation-style outputs.",
    ),
    SkillTarget(
        id="anthropic-canvas-design",
        repo="anthropics/skills",
        path="skills/canvas-design",
        fit_score=74,
        tags=["visual-philosophy", "design-language", "art-direction"],
        reason="Useful inspiration for visual language exploration.",
    ),
]


AGENT_MAPPING = {
    "input_loader": ["openai-pdf", "anthropic-pptx", "anthropic-docx"],
    "content_analyzer": ["openai-pdf", "openai-define-goal"],
    "approval_gate": ["openai-define-goal"],
    "logic_designer": ["openai-define-goal", "anthropic-theme-factory"],
    "prompt_styler": ["openai-imagegen", "anthropic-theme-factory", "anthropic-canvas-design"],
    "image_generator": ["openai-imagegen"],
}


def refresh_catalog(output_path: Path) -> dict[str, Any]:
    records: list[dict[str, Any]] = []
    sources = sorted({f"https://api.github.com/repos/{x.repo}/contents/skills" for x in SKILL_TARGETS})

    for target in SKILL_TARGETS:
        listing = _github_list(target.repo, target.path)
        names = {str(item.get("name", "")) for item in listing}
        if "SKILL.md" not in names:
            raise RuntimeError(f"SKILL.md not found: {target.repo}/{target.path}")

        skill_text = _fetch_text(RAW_BASE.format(repo=target.repo, path=f"{target.path}/SKILL.md"))
        license_text = ""
        if "LICENSE.txt" in names:
            license_text = _fetch_text(RAW_BASE.format(repo=target.repo, path=f"{target.path}/LICENSE.txt"))

        skill_name = _extract_frontmatter(skill_text, "name") or Path(target.path).name
        description = _extract_frontmatter(skill_text, "description")
        license_label, usage_mode, compliance_note = _classify_license(target.repo, license_text)
        records.append(
            {
                "id": target.id,
                "provider": target.repo.split("/")[0],
                "repo": target.repo,
                "skill_name": skill_name,
                "skill_url": HTML_BASE.format(repo=target.repo, path=f"{target.path}/SKILL.md"),
                "license": license_label,
                "usage_mode": usage_mode,
                "fit_score": target.fit_score,
                "tags": target.tags,
                "reason": target.reason if not description else f"{target.reason} ({description})",
                "compliance_note": compliance_note,
            }
        )

    payload = {
        "generated_at": str(date.today()),
        "sources": sources,
        "skills": records,
        "agent_mapping": AGENT_MAPPING,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def _github_list(repo: str, path: str) -> list[dict[str, Any]]:
    url = GITHUB_API.format(repo=repo, path=path)
    text = _fetch_text(url)
    data = json.loads(text)
    if not isinstance(data, list):
        raise RuntimeError(f"Unexpected GitHub API response for {repo}/{path}")
    return data


def _fetch_text(url: str) -> str:
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"})
    last_error: Exception | None = None
    for attempt in range(4):
        try:
            with urlopen(request, timeout=30) as response:
                return response.read().decode("utf-8")
        except Exception as exc:  # pragma: no cover - network dependent path
            last_error = exc
            if attempt < 3:
                time.sleep(1.5 * (attempt + 1))
                continue
            break
    raise RuntimeError(f"Failed to fetch URL after retries: {url}") from last_error


def _extract_frontmatter(text: str, key: str) -> str:
    match = re.search(rf"^{re.escape(key)}:\s*(.+)$", text, flags=re.MULTILINE)
    if not match:
        return ""
    value = match.group(1).strip()
    if value.startswith((">-", "|-", ">", "|")):
        return value
    return value.strip('"').strip("'")


def _classify_license(repo: str, license_text: str) -> tuple[str, str, str]:
    lower = license_text.lower()
    if "apache license" in lower:
        return "Apache-2.0", "allow_local_copy", ""
    if repo.startswith("anthropics/"):
        return (
            "Anthropic Proprietary",
            "link_only_review",
            "Anthropic LICENSE restricts extraction/copying outside their service; keep as reference link only.",
        )
    return "Unknown", "link_only_review", "License needs manual review."


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Refresh GitHub skill catalog for internal agent assignment.")
    parser.add_argument(
        "--output",
        default="configs/agent_skill_assignments.github.json",
        help="Output JSON path.",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    out_path = Path(args.output)
    payload = refresh_catalog(out_path)
    print(f"Refreshed {len(payload['skills'])} skill records -> {out_path}")


if __name__ == "__main__":
    main()
