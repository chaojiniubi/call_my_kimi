"""任务规划器测试

测试 TaskPlanner 的 decide 方法，包括：
- 简单任务复杂度判断
- JSON 响应解析
- PlanDecision 模型验证
"""

from src.core.planner import PlanDecision, TaskPlanner
from src.models.message import Command


def test_decide_simple(mocker):
    """测试简单任务复杂度判断"""
    planner = TaskPlanner(None)
    mocker.patch.object(
        planner,
        "_ask_llm",
        return_value='{"complexity": "simple", "reason": "small doc task"}',
    )
    d = planner.decide(Command(project="p", task="补充 README", user_id="u"))
    assert d.complexity == "simple"
    assert d.reason == "small doc task"


def test_decide_complex(mocker):
    """测试复杂任务复杂度判断"""
    planner = TaskPlanner(None)
    mocker.patch.object(
        planner,
        "_ask_llm",
        return_value='{"complexity": "complex", "reason": "multi-step refactor"}',
    )
    d = planner.decide(Command(project="p", task="重构整个项目", user_id="u"))
    assert d.complexity == "complex"
    assert d.reason == "multi-step refactor"


def test_decide_strips_backticks(mocker):
    """测试 LLM 返回带 markdown 代码块标记时的处理"""
    planner = TaskPlanner(None)
    mocker.patch.object(
        planner,
        "_ask_llm",
        return_value='```json\n{"complexity": "simple", "reason": "test"}\n```',
    )
    d = planner.decide(Command(project="p", task="t", user_id="u"))
    assert d.complexity == "simple"
    assert d.reason == "test"


def test_decide_invalid_json_fallback(mocker):
    """测试 LLM 返回非 JSON 时按简单任务处理"""
    planner = TaskPlanner(None)
    mocker.patch.object(
        planner,
        "_ask_llm",
        return_value="这不是 JSON",
    )
    d = planner.decide(Command(project="p", task="t", user_id="u"))
    assert d.complexity == "simple"
    assert "LLM 返回格式异常" in d.reason
