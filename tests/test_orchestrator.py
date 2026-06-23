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
async def test_kimi_mode_enter_and_exit(orch):
    orch._enter_kimi_mode("u1", "call_my_kimi")
    assert orch._is_kimi_mode("u1") is True

    out = await orch._handle_kimi_mode("u1", "退出kimi code")
    assert "已退出" in out.text
    assert orch._is_kimi_mode("u1") is False
