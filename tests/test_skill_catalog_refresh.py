import json
from pathlib import Path
from unittest.mock import patch

from research_roadmap.skills import catalog_refresh


def test_refresh_catalog_writes_output(tmp_path: Path):
    output = tmp_path / "catalog.json"

    def fake_github_list(repo: str, path: str):
        return [{"name": "SKILL.md"}, {"name": "LICENSE.txt"}]

    def fake_fetch_text(url: str):
        if url.endswith("SKILL.md"):
            return '---\nname: fake-skill\ndescription: "fake desc"\n---\n'
        if url.endswith("LICENSE.txt"):
            return "Apache License Version 2.0"
        return "[]"

    with patch.object(catalog_refresh, "_github_list", side_effect=fake_github_list), patch.object(
        catalog_refresh, "_fetch_text", side_effect=fake_fetch_text
    ):
        payload = catalog_refresh.refresh_catalog(output)

    assert output.exists()
    data = json.loads(output.read_text(encoding="utf-8"))
    assert data["agent_mapping"]["image_generator"] == ["openai-imagegen"]
    assert len(data["skills"]) == len(catalog_refresh.SKILL_TARGETS)
    assert payload["skills"][0]["usage_mode"] == "allow_local_copy"
