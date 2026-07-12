"""测试 Orchestrator 对直连 Kimi 意图的直接拦截"""

from pathlib import Path

import pytest
from unittest.mock import MagicMock

from src.core.orchestrator import AgentOrchestrator


@pytest.fixture
def orch(tmp_path):
    cfg = MagicMock()
    cfg.security.workspace = str(tmp_path)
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


class TestDirectKimiRequestDetection:
    """直连 Kimi 意图关键词检测"""

    @pytest.mark.parametrize("text", [
        "直连kimi",
        "直连 kimi",
        "进入kimi模式",
        "使用 kimi",
        "让kimi起来干活",
        "kimi直连",
        "打开 kimi",
    ])
    def test_detects_direct_kimi_request(self, orch, text):
        assert orch._is_direct_kimi_request(text) is True

    @pytest.mark.parametrize("text", [
        "你好",
        "帮我改一下代码",
        "kimi 是什么",
        "call_my_kimi 怎么运行",
    ])
    def test_rejects_non_direct_kimi_request(self, orch, text):
        assert orch._is_direct_kimi_request(text) is False


class TestExtractProjectFromText:
    """从用户文本中提取项目名"""

    def test_extracts_existing_project(self, orch, tmp_path):
        (tmp_path / "call_my_kimi").mkdir()
        (tmp_path / "AgentGuard").mkdir()

        assert orch._extract_project_from_text("直连kimi AgentGuard") == "AgentGuard"
        assert orch._extract_project_from_text("用 kimi 改 call_my_kimi") == "call_my_kimi"

    def test_returns_none_when_no_project_mentioned(self, orch, tmp_path):
        (tmp_path / "proj1").mkdir()
        assert orch._extract_project_from_text("直连kimi") is None
