import base64
import logging
import re
import shutil
import subprocess
import time
from datetime import datetime
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path

from openai import OpenAI

from ..config import Backend

logger = logging.getLogger(__name__)


@dataclass
class ImageGeneratorAgent:
    backend: Backend
    image_model: str
    codex_exec_timeout_sec: int = 900

    def generate(
        self,
        prompt: str,
        output_path: Path,
        image_model: str | None = None,
        references: list[str] | None = None,
    ) -> Path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        if self.backend == Backend.CODEX:
            return self._generate_with_codex(prompt, output_path, image_model, references)

        if self.backend != Backend.OPENAI:
            # Mock mode persists prompt for quick iteration without API costs.
            output_path.with_suffix(".prompt.txt").write_text(prompt, encoding="utf-8")
            return output_path.with_suffix(".prompt.txt")

        client = OpenAI()
        model_name = image_model or self.image_model
        references = [r for r in (references or []) if Path(r).exists()]

        result = None
        if references:
            # Use edit mode with reference images so style transfer is grounded in real input images.
            with ExitStack() as stack:
                files = [stack.enter_context(open(path, "rb")) for path in references[:4]]
                try:
                    result = client.images.edit(
                        model=model_name,
                        image=files if len(files) > 1 else files[0],
                        prompt=prompt,
                        size="1536x1024",
                        input_fidelity="high",
                    )
                except Exception as edit_exc:
                    if len(files) > 1:
                        logger.warning(
                            "OpenAI image edit failed with %d references; retrying with first reference only. Error: %s",
                            len(files),
                            edit_exc,
                        )
                        try:
                            result = client.images.edit(
                                model=model_name,
                                image=files[0],
                                prompt=prompt,
                                size="1536x1024",
                                input_fidelity="high",
                            )
                        except Exception as single_edit_exc:
                            logger.warning(
                                "OpenAI image edit single-reference fallback failed; using prompt-only generation. Error: %s",
                                single_edit_exc,
                            )
                            result = client.images.generate(
                                model=model_name,
                                prompt=prompt,
                                size="1536x1024",
                            )
                    else:
                        logger.warning(
                            "OpenAI image edit failed; using prompt-only generation fallback. Error: %s",
                            edit_exc,
                        )
                        result = client.images.generate(
                            model=model_name,
                            prompt=prompt,
                            size="1536x1024",
                        )
        else:
            result = client.images.generate(
                model=model_name,
                prompt=prompt,
                size="1536x1024",
            )

        if not result.data or not getattr(result.data[0], "b64_json", None):
            raise RuntimeError("No image data returned from OpenAI image API.")
        image_bytes = base64.b64decode(result.data[0].b64_json)
        output_path.write_bytes(image_bytes)
        return output_path

    def _generate_with_codex(
        self,
        prompt: str,
        output_path: Path,
        image_model: str | None = None,
        references: list[str] | None = None,
    ) -> Path:
        model_name = (image_model or self.image_model).strip() or self.image_model
        refs = [str(Path(r)) for r in (references or []) if Path(r).exists()][:4]

        instruction = (
            "Generate exactly one high-quality scientific roadmap image.\n"
            "Use attached reference images as style guidance when provided.\n"
            "Do not run shell commands.\n"
            "Return exactly: DONE\n\n"
            f"Image prompt:\n{prompt}\n"
        )
        start_ts = time.time()
        codex_bin = self._resolve_codex_executable()
        cmd = [
            codex_bin,
            "exec",
            "--skip-git-repo-check",
            "--ephemeral",
            "--model",
            model_name,
        ]
        for ref in refs:
            cmd.extend(["--image", ref])
        cmd.append("-")

        proc = subprocess.run(
            cmd,
            input=instruction,
            text=True,
            capture_output=True,
            encoding="utf-8",
            errors="ignore",
            timeout=max(120, int(self.codex_exec_timeout_sec)),
        )
        combined_output = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
        if proc.returncode != 0:
            raise RuntimeError(f"codex image generation failed: {combined_output}")

        session_id = self._extract_session_id(combined_output)
        if not session_id:
            raise RuntimeError("codex image generation succeeded but session id was not found in output.")

        generated_path = self._locate_generated_image(session_id=session_id, start_ts=start_ts)
        if not generated_path:
            raise RuntimeError(
                f"codex image generation finished but no generated image found for session {session_id}."
            )

        shutil.copy2(generated_path, output_path)
        metadata = output_path.with_suffix(".codex.meta.txt")
        metadata.write_text(
            "\n".join(
                [
                    f"session_id={session_id}",
                    f"model={model_name}",
                    f"generated_source={generated_path}",
                    f"copied_to={output_path}",
                    f"generated_at={datetime.now().isoformat(timespec='seconds')}",
                ]
            ),
            encoding="utf-8",
        )
        return output_path

    @staticmethod
    def _resolve_codex_executable() -> str:
        return shutil.which("codex.cmd") or shutil.which("codex") or "codex"

    @staticmethod
    def _extract_session_id(text: str) -> str | None:
        match = re.search(r"session id:\s*([0-9a-f\-]+)", text, flags=re.IGNORECASE)
        if match:
            return match.group(1)
        return None

    @staticmethod
    def _locate_generated_image(session_id: str, start_ts: float) -> Path | None:
        session_dir = Path.home() / ".codex" / "generated_images" / session_id
        if not session_dir.exists():
            return None
        candidates = sorted(
            [
                p
                for p in session_dir.glob("*")
                if p.is_file() and p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}
            ],
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        if not candidates:
            return None
        for candidate in candidates:
            if candidate.stat().st_mtime >= start_ts - 30:
                return candidate
        return candidates[0]
