"""任务规划器测试

测试 TaskPlanner 的 decide 方法，包括：
- 简单任务复杂度判断
- JSON 响应解析
- PlanDecision 模型验证
"""

import asyncio
import pytest
from src.core.planner import PlanDecision, TaskPlanner
from src.models.message import Command


class FakeLLM:
    def __init__(self, response):
        self._response = response

    async def ask(self, prompt: str) -> str:
        return self._response


@pytest.mark.asyncio
async def test_decide_simple():
    """测试简单任务复杂度判断"""
    planner = TaskPlanner(FakeLLM('{"complexity": "simple", "reason": "small doc task"}'))
    d = await planner.decide(Command(project="p", task="补充 README", user_id="u"))
    assert d.complexity == "simple"
    assert d.reason == "small doc task"


@pytest.mark.asyncio
async def test_decide_complex():
    """测试复杂任务复杂度判断"""
    planner = TaskPlanner(FakeLLM('{"complexity": "complex", "reason": "multi-step refactor"}'))
    d = await planner.decide(Command(project="p", task="重构整个项目", user_id="u"))
    assert d.complexity == "complex"
    assert d.reason == "multi-step refactor"


@pytest.mark.asyncio
async def test_decide_strips_backticks():
    """测试 LLM 返回带 markdown 代码块标记时的处理"""
    planner = TaskPlanner(FakeLLM('```json\n{"complexity": "simple", "reason": "test"}\n```'))
    d = await planner.decide(Command(project="p", task="t", user_id="u"))
    assert d.complexity == "simple"
    assert d.reason == "test"


@pytest.mark.asyncio
async def test_decide_invalid_json_fallback():
    """测试 LLM 返回非 JSON 时按简单任务处理"""
    planner = TaskPlanner(FakeLLM("这不是 JSON"))
    d = await planner.decide(Command(project="p", task="t", user_id="u"))
    assert d.complexity == "simple"
    assert "LLM 返回格式异常" in d.reason
