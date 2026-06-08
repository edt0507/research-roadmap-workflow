from pathlib import Path

from research_roadmap.io.loaders import load_source


def test_text_loader_encoding_fallback(tmp_path: Path):
    path = tmp_path / "cn.txt"
    path.write_bytes("中文内容".encode("gb18030"))
    loaded = load_source(path)
    assert "中文内容" in loaded.raw_text
