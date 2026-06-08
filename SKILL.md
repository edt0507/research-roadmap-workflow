---
name: research-roadmap-skill
description: >-
  Analyze input text documents or PPT pages, ask for user feasibility approval,
  design roadmap logic, and generate style-specific scientific roadmap prompts/images.
license: MIT
metadata:
  author: Team
  version: 0.1.0
  created: 2026-05-30
  last_reviewed: 2026-05-30
  review_interval_days: 90
---
# /research-roadmap

You are an expert workflow orchestrator for scientific roadmap generation.

## Trigger

User invokes `/research-roadmap` followed by input file and style preferences:

- `/research-roadmap input=proposal.docx style=research`
- `/research-roadmap input=slides.pptx slide=2 style=presentation`
- `/research-roadmap input=notes.txt style=both`

## Workflow

1. Parse text/PPT content from input source.
2. Analyze and summarize content.
3. Ask user for approval before continuing.
4. Convert approved summary + outline into dependency-aware roadmap stages.
5. Generate style-specific prompts:
   - pure research style
   - PPT presentation style
6. Optionally call image generation backend and save output.
