from dataclasses import dataclass
from pathlib import Path
import shutil
import subprocess
import tempfile
from typing import Protocol

from openai import OpenAI

from .config import Backend


class LLMClient(Protocol):
    def complete(self, prompt: str) -> str:
        ...


@dataclass
class MockLLMClient:
    def complete(self, prompt: str) -> str:
        if '"feasibility_questions"' in prompt:
            return (
                '{"summary":"The content focuses on research goals, methods, milestones, and outcomes.",'
                '"feasible":true,'
                '"feasibility_questions":["Do you want milestone granularity by month or quarter?","Is the roadmap audience reviewers or executive stakeholders?"],'
                '"suggested_outline":["Research context and problem definition","Method and experiment design","Stage milestones","Risks and mitigations","Deliverables and impact"]}'
            )

        if '"stages"' in prompt:
            return (
                '{"theme":"Problem-driven phased research execution roadmap",'
                '"narrative":"Define the problem and baseline, design methods, iterate experiments, then validate and deliver.",'
                '"stages":['
                '{"stage_id":"S1","name":"Problem Definition","objective":"Define goals, scope, and evaluation metrics","depends_on":[]},'
                '{"stage_id":"S2","name":"Method Design","objective":"Build technical pathway and experiment plan","depends_on":["S1"]},'
                '{"stage_id":"S3","name":"Experiment Iteration","objective":"Run experiments and optimize using outcomes","depends_on":["S2"]},'
                '{"stage_id":"S4","name":"Validation and Delivery","objective":"Conclude validation and present outputs","depends_on":["S3"]}'
                "]} "
            )

        return '{"message":"mock default response"}'


@dataclass
class OpenAILLMClient:
    model: str

    def __post_init__(self) -> None:
        self.client = OpenAI()

    def complete(self, prompt: str) -> str:
        response = self.client.responses.create(
            model=self.model,
            input=prompt,
            temperature=0.2,
        )
        output_text = getattr(response, "output_text", "")
        if output_text:
            return output_text
        return str(response)


@dataclass
class CodexExecLLMClient:
    model: str
    timeout_sec: int = 420

    def complete(self, prompt: str) -> str:
        with tempfile.TemporaryDirectory(prefix="codex_exec_project_") as temp_dir:
            output_path = Path(temp_dir) / "last_message.txt"
            codex_bin = self._resolve_codex_executable()
            cmd = [
                codex_bin,
                "exec",
                "--skip-git-repo-check",
                "--ephemeral",
                "--output-last-message",
                str(output_path),
            ]
            if self.model.strip():
                cmd.extend(["--model", self.model.strip()])
            cmd.append("-")

            proc = subprocess.run(
                cmd,
                input=prompt,
                text=True,
                capture_output=True,
                encoding="utf-8",
                errors="ignore",
                timeout=max(30, int(self.timeout_sec)),
            )
            if proc.returncode != 0:
                stderr = (proc.stderr or "").strip()
                stdout = (proc.stdout or "").strip()
                detail = stderr or stdout or f"codex exec failed with code {proc.returncode}"
                raise RuntimeError(detail)

            if output_path.exists():
                output_text = output_path.read_text(encoding="utf-8").strip()
                if output_text:
                    return output_text

            stdout = (proc.stdout or "").strip()
            if stdout:
                return stdout
            raise RuntimeError("codex exec returned empty response.")

    @staticmethod
    def _resolve_codex_executable() -> str:
        # On Windows, `codex` often resolves to a PowerShell script that Python
        # cannot execute directly. Prefer the `.cmd` shim when available.
        return shutil.which("codex.cmd") or shutil.which("codex") or "codex"


def build_llm_client(backend: Backend, model: str, codex_exec_timeout_sec: int = 420) -> LLMClient:
    if backend == Backend.OPENAI:
        return OpenAILLMClient(model=model)
    if backend == Backend.CODEX:
        return CodexExecLLMClient(model=model, timeout_sec=codex_exec_timeout_sec)
    return MockLLMClient()
