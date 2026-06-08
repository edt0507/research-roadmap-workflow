from pathlib import Path

from docx import Document
from pptx import Presentation

from ..models import SourceContent


TEXT_SUFFIXES = {".txt", ".md", ".markdown"}
DOCX_SUFFIXES = {".docx"}
PPTX_SUFFIXES = {".pptx"}
PDF_SUFFIXES = {".pdf"}


def load_source(path: Path, slide_index: int | None = None) -> SourceContent:
    suffix = path.suffix.lower()
    if suffix in TEXT_SUFFIXES:
        text = _read_text_with_fallback(path)
        return SourceContent(source_path=path, title=path.stem, raw_text=text)

    if suffix in DOCX_SUFFIXES:
        return _load_docx(path)

    if suffix in PPTX_SUFFIXES:
        return _load_pptx(path, slide_index=slide_index)

    if suffix in PDF_SUFFIXES:
        return _load_pdf(path)

    raise ValueError(f"Unsupported source type: {suffix}")


def _read_text_with_fallback(path: Path) -> str:
    for encoding in ("utf-8", "gb18030", "gbk"):
        try:
            return path.read_text(encoding=encoding)
        except UnicodeDecodeError:
            continue
    # Last resort keeps workflow moving on mixed-encoding text files.
    return path.read_text(encoding="utf-8", errors="replace")


def _load_docx(path: Path) -> SourceContent:
    doc = Document(str(path))
    paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    text = "\n".join(paragraphs)
    return SourceContent(
        source_path=path,
        title=path.stem,
        raw_text=text,
        metadata={"paragraph_count": len(paragraphs)},
    )


def _load_pptx(path: Path, slide_index: int | None = None) -> SourceContent:
    deck = Presentation(str(path))
    slide_count = len(deck.slides)

    if slide_count == 0:
        raise ValueError("The PPT file has no slides.")

    target_indexes = [slide_index] if slide_index is not None else list(range(slide_count))
    for idx in target_indexes:
        if idx < 0 or idx >= slide_count:
            raise ValueError(f"slide_index out of range: {idx}, max={slide_count - 1}")

    chunks: list[str] = []
    for idx in target_indexes:
        slide = deck.slides[idx]
        chunks.append(f"# Slide {idx + 1}")
        for shape in slide.shapes:
            if hasattr(shape, "text") and shape.text:
                value = shape.text.strip()
                if value:
                    chunks.append(value)
        if slide.has_notes_slide:
            notes_text = slide.notes_slide.notes_text_frame.text.strip()
            if notes_text:
                chunks.append("Notes:")
                chunks.append(notes_text)

    raw_text = "\n".join(chunks).strip()
    return SourceContent(
        source_path=path,
        title=path.stem,
        raw_text=raw_text,
        metadata={
            "slide_count": slide_count,
            "loaded_slides": [i + 1 for i in target_indexes],
        },
    )


def _load_pdf(path: Path) -> SourceContent:
    try:
        from pypdf import PdfReader
    except Exception as exc:  # pragma: no cover - env dependent
        raise RuntimeError("PDF input requires `pypdf`. Please install it first.") from exc

    reader = PdfReader(str(path))
    chunks: list[str] = []
    for idx, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        text = text.strip()
        if text:
            chunks.append(f"# Page {idx}")
            chunks.append(text)
    raw_text = "\n".join(chunks).strip()
    return SourceContent(
        source_path=path,
        title=path.stem,
        raw_text=raw_text,
        metadata={
            "page_count": len(reader.pages),
            "extracted_pages": len(chunks) // 2 if chunks else 0,
        },
    )
