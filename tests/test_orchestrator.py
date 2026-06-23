import pytest
from unittest.mock import AsyncMock, MagicMock

from src.core.orchestrator import AgentOrchestrator
from src.models.message import IncomingMessage


@pytest.fixture
def orch():
    cfg = MagicMock()
    cfg.security.workspace = "/workspace"
    cfg.agent.kimi_mode.force_exit_phrases = ["退出kimi code"]
    cfg.agent.kimi_mode.ambiguous_exit_phrases = ["退出"]
    cfg.agent.kimi_mode.timeout_seconds = 1800
    adapter = MagicMock()
    return AgentOrchestrator(cfg, adapter)


@pytest.mark.anyio
async def test_kimi_mode_ambiguous_exit(orch):
    orch._enter_kimi_mode("u1", "call_my_kimi")
    out = await orch._handle_kimi_mode("u1", "退出")
    assert "回复「确认」退出" in out.text
    assert "u1" in orch._kimi_pending_exit


@pytest.mark.anyio
async def test_kimi_mode_confirm_exit(orch):
    orch._enter_kimi_mode("u1", "call_my_kimi")
    await orch._handle_kimi_mode("u1", "退出")
    out = await orch._handle_kimi_mode("u1", "确认")
    assert "已退出" in out.text
    assert orch._is_kimi_mode("u1") is False


@pytest.mark.anyio
async def test_kimi_mode_cancel_exit(orch):
    orch._enter_kimi_mode("u1", "call_my_kimi")
    await orch._handle_kimi_mode("u1", "退出")
    out = await orch._handle_kimi_mode("u1", "取消")
    assert "继续" in out.text
    assert orch._is_kimi_mode("u1") is True


@pytest.mark.anyio
async def test_kimi_mode_normal_message(orch):
    orch._enter_kimi_mode("u1", "call_my_kimi")
    orch.ai.execute = AsyncMock(return_value=MagicMock(
        stdout="hello", stderr="", exit_code=0
    ))
    out = await orch._handle_kimi_mode("u1", "帮我改一下")
    assert "hello" in out.text
    orch.ai.execute.assert_awaited_once()
    orch._enter_kimi_mode("u1", "call_my_kimi")
    assert orch._is_kimi_mode("u1") is True

@pytest.mark.anyio
async def test_handle_enters_kimi_mode_flow(orch):
    orch.llm.ask = MagicMock(return_value="true")

    out = await orch.handle(IncomingMessage(user_id="u1", text="我要直接跟 kimi 说"))
    assert "请告诉我你想操作" in out.text
    assert "u1" in orch._kimi_pending_project

