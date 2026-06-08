# Research Roadmap Workflow

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](#)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](./LICENSE)
[![Tests](https://img.shields.io/badge/tests-18%20passed-success)](#)
[![Release](https://img.shields.io/badge/release-v0.1.0-orange)](./docs/RELEASE_v0.1.0.md)

English | [中文说明](#中文说明)

Automated multi-agent workflow for generating scientific roadmap diagrams from text documents or PPT pages.

## Highlights

- Multi-format input: `txt`, `md`, `docx`, `pptx`, `pdf`
- Multi-agent orchestration: analysis -> planning -> prompt styling -> image generation
- Confirmation gate before image generation
- Two visual styles: `research` and `presentation`
- Two complexity levels: `simplified` and `detailed`
- One run outputs 4 images (`2 styles x 2 complexities`)
- Backend options: `mock`, `openai`, `codex`
- Built-in reference gallery: the repo's committed preview images in `assets/previews/` are used by default

## Demo Gallery

### Research / Simplified

![research-simplified](assets/previews/roadmap_research_simplified.png)

### Research / Detailed

![research-detailed](assets/previews/roadmap_research_detailed.png)

### Presentation / Simplified

![presentation-simplified](assets/previews/roadmap_presentation_simplified.png)

### Presentation / Detailed

![presentation-detailed](assets/previews/roadmap_presentation_detailed.png)

## Install

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
```

## Quick Start

### Pipeline only (no image)

```powershell
research-roadmap --input "notes.docx" --style both --backend mock
```

### Full generation with Codex account mode

```powershell
research-roadmap --input "notes.pdf" --style both --backend codex --text-model gpt-5.3-codex --image-model gpt-5.3-codex --generate-image
```

By default, the workflow uses the committed preview images under `assets/previews/` as the reference set.
You only need `--reference-dir` if you want to override those built-in samples.

### Full generation with OpenAI API

```powershell
$env:OPENAI_API_KEY="<your_key>"
research-roadmap --input "notes.pdf" --style both --backend openai --text-model gpt-4.1-mini --image-model gpt-image-1 --generate-image
```

## Key CLI Options

- `--style`: `research | presentation | both`
- `--complexity-variants`: `both` (default) or `single`
- `--complexity-mode`: `auto | simplified | detailed` (used when variants=`single`)
- `--prompt-mode`: `minimal | full`
- `--reference-dir`: optional override for the built-in preview reference gallery
- `--max-references-research`, `--max-references-presentation`
- `--skills-config`: internal skill recommendation config
- `--auto-approve`: skip interactive confirmations

## Confirmation Gate

Before image generation, pipeline writes and confirms:

- `text_conclusion_for_confirmation.json`
- `text_conclusion_confirmation.json`

## Output Structure

Outputs are written under `outputs/<timestamp>/`.

Typical artifacts:

- `analysis.json`
- `analysis_approved.json`
- `roadmap_plan.json`
- `prompts_research_simplified.json`
- `prompts_research_detailed.json`
- `prompts_presentation_simplified.json`
- `prompts_presentation_detailed.json`
- `roadmap_research_simplified.png`
- `roadmap_research_detailed.png`
- `roadmap_presentation_simplified.png`
- `roadmap_presentation_detailed.png`

## Project Structure

```text
src/research_roadmap/
  cli.py
  pipeline.py
  config.py
  llm.py
  routing.py
  models.py
  agents/
  io/
  skills/
configs/
scripts/
tests/
assets/previews/
```

## Docs

- Skill spec: [SKILL.md](./SKILL.md)
- Release notes: [docs/RELEASE_v0.1.0.md](./docs/RELEASE_v0.1.0.md)
- Contributing: [CONTRIBUTING.md](./CONTRIBUTING.md)
- Changelog: [CHANGELOG.md](./CHANGELOG.md)

## Tests

```powershell
pytest -q
```

## License

MIT

---

## 中文说明

该项目用于将文档或 PPT 内容自动转化为科研路线图，采用多 Agent 流程：

1. 内容解析与分析
2. 路线规划与逻辑依赖生成
3. 输出文本结论并等待用户确认
4. 按风格与复杂度生成提示词与图片

核心特点：

- 输入支持：`txt/md/docx/pptx/pdf`
- 输出风格：科研风格、PPT 展示风格
- 输出复杂度：简版、详版
- 一次运行输出四张图（2 风格 x 2 复杂度）
- 支持 `mock/openai/codex` 后端

常用命令（Codex 模式）：

```powershell
research-roadmap --input "notes.pdf" --style both --backend codex --text-model gpt-5.3-codex --image-model gpt-5.3-codex --complexity-variants both --generate-image
```
