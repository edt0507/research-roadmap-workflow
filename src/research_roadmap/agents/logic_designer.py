from dataclasses import dataclass

from ..llm import LLMClient
from ..models import AnalysisResult, RoadmapPlan, StageNode
from ..utils import extract_first_json_object


@dataclass
class LogicDesignerAgent:
    llm: LLMClient

    def run(self, analysis: AnalysisResult) -> RoadmapPlan:
        prompt = f"""
You are a roadmap planning expert.
Build a dependency-aware research roadmap from analysis input.
Return strict JSON only.

Required schema:
{{
  "theme": "string",
  "narrative": "string",
  "stages": [
    {{
      "stage_id": "S1",
      "name": "string",
      "objective": "string",
      "depends_on": []
    }}
  ]
}}

Input summary:
{analysis.summary}

Input outline:
{analysis.suggested_outline}
"""
        try:
            data = extract_first_json_object(self.llm.complete(prompt))
            stages = self._parse_stages(data.get("stages"))
            if not stages:
                stages = self._fallback_stages(analysis.suggested_outline)
            return RoadmapPlan(
                theme=str(data.get("theme", "科研路线图")).strip(),
                narrative=str(data.get("narrative", "从问题定义到成果交付的阶段化推进路径。")).strip(),
                stages=stages,
            )
        except Exception:
            return RoadmapPlan(
                theme="科研路线图",
                narrative="从研究问题定义开始，经过方案设计与实验迭代，最终完成验证与交付。",
                stages=self._fallback_stages(analysis.suggested_outline),
            )

    @staticmethod
    def _parse_stages(raw: object) -> list[StageNode]:
        if not isinstance(raw, list):
            return []
        stages: list[StageNode] = []
        for item in raw:
            if not isinstance(item, dict):
                continue
            stage_id = str(item.get("stage_id", "")).strip()
            name = str(item.get("name", "")).strip()
            objective = str(item.get("objective", "")).strip()
            depends_on_raw = item.get("depends_on", [])
            depends_on = [str(x).strip() for x in depends_on_raw if str(x).strip()] if isinstance(depends_on_raw, list) else []
            if stage_id and name and objective:
                stages.append(
                    StageNode(
                        stage_id=stage_id,
                        name=name,
                        objective=objective,
                        depends_on=depends_on,
                    )
                )
        return stages

    @staticmethod
    def _fallback_stages(outline: list[str]) -> list[StageNode]:
        if outline:
            stages: list[StageNode] = []
            for idx, title in enumerate(outline, start=1):
                stage_id = f"S{idx}"
                depends = [f"S{idx - 1}"] if idx > 1 else []
                stages.append(
                    StageNode(
                        stage_id=stage_id,
                        name=title,
                        objective=f"完成“{title}”的核心任务与评价指标。",
                        depends_on=depends,
                    )
                )
            return stages

        return [
            StageNode(stage_id="S1", name="问题定义", objective="明确目标和评价标准"),
            StageNode(stage_id="S2", name="方案设计", objective="形成技术方案与实验计划", depends_on=["S1"]),
            StageNode(stage_id="S3", name="实验迭代", objective="执行实验并优化方法", depends_on=["S2"]),
            StageNode(stage_id="S4", name="验证交付", objective="完成总结验证与展示", depends_on=["S3"]),
        ]
