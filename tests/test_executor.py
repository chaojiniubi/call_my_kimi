"""测试 executor 模块

使用 unittest.mock 对 GitOperator、MessageFormatter 和
CodeAssistantAdapter 进行 mock，验证 Executor.run 的编排逻辑。
"""

import pytest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

from src.config import Settings, SecurityConfig, BehaviorConfig, ToolConfig, PlatformConfig, LLMConfig
from src.core.executor import Executor
from src.models.message import Command, OutgoingMessage, ExecutionResult


@pytest.fixture
def mock_settings():
    """构造包含 workspace 和 behavior 的 Settings mock"""
    return Settings(
        platform=PlatformConfig(type="test", app_id="a", app_secret="s"),
        security=SecurityConfig(whitelist=["*"], workspace="/tmp/workspace"),
        llm=LLMConfig(provider="test", model="m", api_key="k"),
        tools={"kimi_code": ToolConfig(command="kimi", default_timeout=600)},
        behavior=BehaviorConfig(max_output_length=3000),
    )


@pytest.fixture
def mock_ai():
    """构造返回固定 ExecutionResult 的 CodeAssistantAdapter mock"""
    ai = AsyncMock()
    ai.execute.return_value = ExecutionResult(
        stdout="done", stderr="", exit_code=0
    )
    return ai


@pytest.fixture
def executor(mock_settings, mock_ai, monkeypatch):
    """构造 Executor 实例，mock git.diff 避免真实调用"""
    ex = Executor(cfg=mock_settings, ai=mock_ai)
    monkeypatch.setattr(ex.git, "diff", AsyncMock(return_value="diff"))
    return ex


@pytest.mark.asyncio
async def test_run_calls_ai_execute(executor, mock_ai):
    """验证 Executor.run 正确调用 ai.execute 并传入路径、任务、超时"""
    cmd = Command(project="demo", task="refactor", user_id="u1")
    msg = await executor.run(cmd)
    mock_ai.execute.assert_awaited_once_with(
        str(Path("/tmp/workspace") / "demo"), "refactor", 600
    )
    assert isinstance(msg, OutgoingMessage)
    assert msg.user_id == "u1"


@pytest.mark.asyncio
async def test_run_returns_formatted_message(executor, mock_ai):
    """验证返回的 OutgoingMessage.text 包含格式化结果和 diff"""
    cmd = Command(project="demo", task="refactor", user_id="u1")
    msg = await executor.run(cmd)
    assert "Kimi Code：" in msg.text
    assert "done" in msg.text
    assert "diff" in msg.text


@pytest.mark.asyncio
async def test_run_with_failed_execution(executor, mock_ai):
    """验证执行失败时返回的消息包含失败标识"""
    mock_ai.execute.return_value = ExecutionResult(
        stdout="", stderr="error", exit_code=1
    )
    cmd = Command(project="demo", task="fix", user_id="u2")
    msg = await executor.run(cmd)
    assert "执行失败" in msg.text
    assert "error" in msg.text
