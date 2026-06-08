# Release v0.1.0

## Chinese / 中文

`v0.1.0` 发布了科研路线图自动绘制的完整可用流程。

### 主要功能

1. 支持多种输入格式：`txt / md / docx / pptx / pdf`
2. 多 Agent 流程：内容分析、可行性确认、逻辑规划、提示词构建、生图执行
3. 文本结论确认闸门：分析与规划结论先确认，再进入生图
4. 双风格输出：`research` 与 `presentation`
5. 双复杂度输出：`simplified` 与 `detailed`
6. 一次可输出四张路线图：`2 风格 x 2 复杂度`
7. 支持参考图库风格引导与 style-aware 选择
8. 支持 `mock / openai / codex` 三种后端

### 典型输出

- `text_conclusion_for_confirmation.json`
- `text_conclusion_confirmation.json`
- `prompts_<style>_<complexity>.json`
- `roadmap_<style>_<complexity>.png`

---

## English

`v0.1.0` delivers a production-ready workflow for automated scientific roadmap generation.

### Highlights

1. Multi-format input support: `txt / md / docx / pptx / pdf`
2. Multi-agent pipeline: analysis, approval, logic planning, prompt styling, image generation
3. Confirmation gate: textual conclusions must be approved before image generation
4. Dual style output: `research` and `presentation`
5. Dual complexity output: `simplified` and `detailed`
6. Four-diagram output in one run: `2 styles x 2 complexities`
7. Reference-library-driven style guidance
8. Three backend modes: `mock / openai / codex`

### Typical Artifacts

- `text_conclusion_for_confirmation.json`
- `text_conclusion_confirmation.json`
- `prompts_<style>_<complexity>.json`
- `roadmap_<style>_<complexity>.png`
