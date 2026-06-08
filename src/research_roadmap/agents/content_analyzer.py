from dataclasses import dataclass

from ..llm import LLMClient
from ..models import AnalysisResult, SourceContent
from ..utils import extract_first_json_object


@dataclass
class ContentAnalyzerAgent:
    llm: LLMClient

    def run(self, content: SourceContent) -> AnalysisResult:
        prompt = f"""
You are a scientific-planning analyst.
Analyze the input content and return strict JSON only.

Required JSON schema:
{{
  "summary": "string",
  "feasible": true,
  "feasibility_questions": ["string", "string"],
  "suggested_outline": ["string", "string"]
}}

Input content:
{content.raw_text}
"""
        try:
            data = extract_first_json_object(self.llm.complete(prompt))
            return AnalysisResult(
                summary=str(data.get("summary", "")).strip() or self._fallback_summary(content.raw_text),
                feasible=bool(data.get("feasible", True)),
                feasibility_questions=self._normalize_list(data.get("feasibility_questions")),
                suggested_outline=self._normalize_list(data.get("suggested_outline")),
            )
        except Exception:
            return AnalysisResult(
                summary=self._fallback_summary(content.raw_text),
                feasible=True,
                feasibility_questions=[
                    "是否需要补充里程碑时间粒度（周/月/季度）？",
                    "路线图最终受众是科研评审还是汇报展示？",
                ],
                suggested_outline=[
                    "研究背景与问题定义",
                    "技术方案与实验设计",
                    "关键里程碑与风险控制",
                    "预期成果与应用落地",
                ],
            )

    @staticmethod
    def _normalize_list(value: object) -> list[str]:
        if not isinstance(value, list):
            return []
        return [str(x).strip() for x in value if str(x).strip()]

    @staticmethod
    def _fallback_summary(raw_text: str) -> str:
        trimmed = " ".join(raw_text.split())
        return trimmed[:500] + ("..." if len(trimmed) > 500 else "")
