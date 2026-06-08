# Changelog

All notable changes to this project are documented in this file.

## [0.1.0] - 2026-05-31

### Added
- End-to-end multi-agent workflow for research roadmap generation.
- Input loaders for txt/md/docx/pptx/pdf.
- Analysis + feasibility stage with approval gate.
- Logic planning stage with dependency-aware roadmap structure.
- Prompt styling for research/presentation visual styles.
- Dual complexity variants (`simplified` and `detailed`) in one run.
- Confirmation gate before image generation (`text_conclusion_for_confirmation.json`).
- Image generation backend support for `openai` and `codex`.
- Reference library selection with per-style limits.
- Skill assignment support from GitHub skill catalog config.
- Test suite for pipeline, routing, loaders, references, and approval logic.

### Notes
- Default output for full generation now includes 4 images:
  - `roadmap_research_simplified.png`
  - `roadmap_research_detailed.png`
  - `roadmap_presentation_simplified.png`
  - `roadmap_presentation_detailed.png`
