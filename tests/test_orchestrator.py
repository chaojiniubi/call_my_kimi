"""测试 Orchestrator 核心流程

验证：
- Kimi 模式已处于时直接转发
- 非 Kimi 模式交给 Agent 处理
- 上下文预警附加到回复
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from src.core.orchestrator import AgentOrchestrator
from src.models.message import IncomingMessage, OutgoingMessage


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def orch():
    cfg = MagicMock()
    cfg.security.workspace = "/workspace"
    cfg.agent.kimi_mode.force_exit_phrases = ["退出kimi code"]
    cfg.agent.kimi_mode.ambiguous_exit_phrases = ["退出"]
    cfg.agent.kimi_mode.timeout_seconds = 1800
    cfg.context.max_tokens = 128000
    cfg.context.warning_threshold = 0.8
    cfg.context.kimi_first_check = 10
    cfg.context.kimi_repeat_check = 5
    adapter = MagicMock()
    ai = MagicMock()
    return AgentOrchestrator(cfg, adapter, ai=ai)


@pytest.mark.anyio
async def test_kimi_mode_forwards_messages(orch):
    """已处于 Kimi 模式时直接转发"""
    orch._enter_kimi_mode("u1", "proj")
    orch.ai.execute = AsyncMock(return_value=MagicMock(
        stdout="ok", stderr="", exit_code=0
    ))

    out = await orch.handle(IncomingMessage(user_id="u1", text="hello"))
    assert "ok" in out.text


@pytest.mark.anyio
async def test_non_kimi_mode_uses_agent(orch):
    """非 Kimi 模式交给 Agent 处理"""
    mock_agent = MagicMock()
    mock_agent.run = AsyncMock(return_value=MagicMock(text="正常回复"))
    mock_monitor = MagicMock()
    mock_monitor.check_agent.return_value = MagicMock(warning_triggered=False)
    orch._get_or_create_agent = MagicMock(return_value=(mock_agent, mock_monitor))

    out = await orch.handle(IncomingMessage(user_id="u1", text="你好"))
    assert out.text == "正常回复"


@pytest.mark.anyio
async def test_context_warning_appended(orch):
    """上下文预警附加到回复"""
    mock_agent = MagicMock()
    mock_agent.run = AsyncMock(return_value=MagicMock(text="正常回复"))
    mock_monitor = MagicMock()
    status = MagicMock()
    status.warning_triggered = True
    mock_monitor.check_agent.return_value = status
    mock_monitor.get_agent_warning.return_value = "预警：上下文使用率 85%"
    orch._get_or_create_agent = MagicMock(return_value=(mock_agent, mock_monitor))

    out = await orch.handle(IncomingMessage(user_id="u1", text="你好"))
    assert "预警：上下文使用率 85%" in out.text
    assert "正常回复" in out.text


@pytest.mark.anyio
async def test_agent_error_handled(orch):
    """Agent 异常被捕获"""
    mock_agent = MagicMock()
    mock_agent.run = AsyncMock(side_effect=Exception("LLM 错误"))
    mock_monitor = MagicMock()
    mock_monitor.check_agent.return_value = MagicMock(warning_triggered=False)
    orch._get_or_create_agent = MagicMock(return_value=(mock_agent, mock_monitor))

    out = await orch.handle(IncomingMessage(user_id="u1", text="你好"))
    assert "Agent 处理失败" in out.text


@pytest.mark.anyio
async def test_kimi_mode_exit(orch):
    """Kimi 模式退出"""
    orch._enter_kimi_mode("u1", "proj")
    out = await orch.handle(IncomingMessage(user_id="u1", text="退出kimi code"))
    assert "已退出" in out.text
    assert not orch._is_kimi_mode("u1")
