"""任务规划器模块

提供 TaskPlanner 用于判断任务复杂度，并生成执行计划决策。
"""

import json

from pydantic import BaseModel

from src.models.message import Command


class PlanDecision(BaseModel):
    """计划决策结果"""

    complexity: str  # "simple" 或 "complex"
    reason: str


class TaskPlanner:
    """任务规划器

    基于 LLM 判断任务复杂度，输出 PlanDecision。
    """

    def __init__(self, llm_client):
        self.llm = llm_client

    async def _ask_llm(self, prompt: str) -> str:
        """向 LLM 发送提示并获取原始字符串响应"""
        return await self.llm.ask(prompt)

    async def decide(self, cmd: Command) -> PlanDecision:
        """根据 Command 判断任务复杂度并返回决策"""
        prompt = (
            f"判断任务复杂度（simple/complex）：项目 {cmd.project}，任务：{cmd.task}。"
            '只返回 JSON：{"complexity":"...","reason":"..."}'
        )
        raw = await self._ask_llm(prompt)
        cleaned = raw.strip()
        # 去除可能的 markdown 代码块标记
        if cleaned.startswith("```"):
            cleaned = cleaned[cleaned.find("\n") + 1 :]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip().strip("`")
        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError:
            return PlanDecision(complexity="simple", reason="LLM 返回格式异常，按简单任务处理")
        return PlanDecision(**data)
