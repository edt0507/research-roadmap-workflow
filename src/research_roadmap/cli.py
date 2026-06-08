import argparse
from pathlib import Path

from .config import Backend, ComplexityMode, ComplexityVariants, PipelineConfig, PromptMode
from .pipeline import ResearchRoadmapPipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="research-roadmap",
        description="Generate research roadmap prompts/images from text docs or PPT pages.",
    )
    parser.add_argument("--input", required=True, help="Path to .txt/.md/.docx/.pptx file.")
    parser.add_argument(
        "--style",
        default="both",
        choices=["research", "presentation", "both"],
        help="Output style mode.",
    )
    parser.add_argument("--slide-index", type=int, default=None, help="0-based slide index for PPT input.")
    parser.add_argument(
        "--backend",
        default="mock",
        choices=["mock", "openai", "codex"],
        help="LLM backend provider.",
    )
    parser.add_argument("--text-model", default="gpt-4.1-mini", help="Text model for analysis and logic generation.")
    parser.add_argument("--image-model", default="gpt-image-1", help="Image model used when --generate-image is set.")
    parser.add_argument(
        "--codex-exec-timeout-sec",
        type=int,
        default=420,
        help="Timeout in seconds for each codex-exec text generation call.",
    )
    parser.add_argument(
        "--routing-config",
        default=None,
        help="Optional JSON file for stage-wise model routing.",
    )
    parser.add_argument(
        "--reference-dir",
        default=None,
        help="Optional override for reference images; defaults to assets/previews inside the repo.",
    )
    parser.add_argument(
        "--max-references-per-style",
        type=int,
        default=5,
        help="Max number of reference images selected for each style.",
    )
    parser.add_argument(
        "--max-references-research",
        type=int,
        default=None,
        help="Override max references for research style only.",
    )
    parser.add_argument(
        "--max-references-presentation",
        type=int,
        default=None,
        help="Override max references for presentation style only.",
    )
    parser.add_argument(
        "--skills-config",
        default=None,
        help="Optional JSON file for GitHub skill assignments to internal agents.",
    )
    parser.add_argument(
        "--max-skills-per-agent",
        type=int,
        default=3,
        help="Max number of recommended skills kept per internal agent.",
    )
    parser.add_argument(
        "--complexity-mode",
        choices=["auto", "simplified", "detailed"],
        default="auto",
        help="Control visual complexity in prompt generation.",
    )
    parser.add_argument(
        "--complexity-variants",
        choices=["single", "both"],
        default="both",
        help="Generate one complexity level or both simplified+detailed variants.",
    )
    parser.add_argument(
        "--allow-cross-style-references",
        action="store_true",
        help="Allow fallback references from other style folders if the target style has too few images.",
    )
    parser.add_argument(
        "--prompt-mode",
        choices=["minimal", "full"],
        default="minimal",
        help="Prompt verbosity for image generation. Minimal is reference-first.",
    )
    parser.add_argument("--output-dir", default="outputs", help="Output root directory.")
    parser.add_argument("--auto-approve", action="store_true", help="Skip interactive approval step.")
    parser.add_argument("--generate-image", action="store_true", help="Generate images, not only prompts.")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    config = PipelineConfig(
        backend=Backend(args.backend),
        text_model=args.text_model,
        image_model=args.image_model,
        codex_exec_timeout_sec=max(30, args.codex_exec_timeout_sec),
        output_dir=Path(args.output_dir),
        routing_config_path=Path(args.routing_config) if args.routing_config else None,
        skills_config_path=Path(args.skills_config) if args.skills_config else None,
        max_skills_per_agent=max(0, args.max_skills_per_agent),
        max_references_per_style=max(0, args.max_references_per_style),
        max_references_research=max(0, args.max_references_research)
        if args.max_references_research is not None
        else None,
        max_references_presentation=max(0, args.max_references_presentation)
        if args.max_references_presentation is not None
        else None,
        strict_style_references=not args.allow_cross_style_references,
        complexity_mode=ComplexityMode(args.complexity_mode),
        complexity_variants=ComplexityVariants(args.complexity_variants),
        prompt_mode=PromptMode(args.prompt_mode),
        auto_approve=args.auto_approve,
        generate_image=args.generate_image,
    )

    pipeline = ResearchRoadmapPipeline(config=config)
    result = pipeline.run(
        input_path=Path(args.input),
        style_mode=args.style,
        slide_index=args.slide_index,
        reference_dir=Path(args.reference_dir) if args.reference_dir else None,
    )

    print("\nWorkflow completed. Output files:")
    for key, value in result.items():
        print(f"- {key}: {value}")


if __name__ == "__main__":
    main()
