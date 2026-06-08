from pathlib import Path

from research_roadmap.config import Style
from research_roadmap.io.reference_library import ReferenceLibrary


def test_reference_library_style_selection(tmp_path: Path):
    research_dir = tmp_path / "research"
    presentation_dir = tmp_path / "presentation"
    research_dir.mkdir(parents=True)
    presentation_dir.mkdir(parents=True)

    payload = b"x" * 3000
    (research_dir / "scientific_academic_01.png").write_bytes(payload)
    (research_dir / "paper_flow_02.jpg").write_bytes(payload)
    (presentation_dir / "ppt_slide_exec_01.png").write_bytes(payload)
    (presentation_dir / "presentation_board_02.jpg").write_bytes(payload)

    library = ReferenceLibrary(tmp_path)
    selected_research = library.select_by_style(Style.RESEARCH, limit=2)
    selected_presentation = library.select_by_style(Style.PRESENTATION, limit=2)

    assert len(selected_research) == 2
    assert len(selected_presentation) == 2
    assert any("research" in x.lower() for x in selected_research)
    assert any("presentation" in x.lower() for x in selected_presentation)


def test_reference_library_strict_style(tmp_path: Path):
    research_dir = tmp_path / "research"
    research_dir.mkdir(parents=True)
    payload = b"x" * 3000
    (research_dir / "scientific_only.png").write_bytes(payload)

    library = ReferenceLibrary(tmp_path)
    strict_selected = library.select_by_style(Style.PRESENTATION, limit=3, strict_style=True)
    fallback_selected = library.select_by_style(Style.PRESENTATION, limit=3, strict_style=False)

    assert strict_selected == []
    assert len(fallback_selected) == 1
