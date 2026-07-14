"""KimiCodeAdapter 单元测试

使用 mock 模拟 Kimi Code Server 客户端，验证适配器行为。
"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.adapters.kimi_code import KimiCodeAdapter, KimiModeFlags
from src.models.message import ExecutionResult


@pytest.fixture
def adapter():
    with (
        patch("src.adapters.kimi_code.KimiServerManager") as MockManager,
        patch("src.adapters.kimi_code.KimiServerClient") as MockClient,
    ):
        manager = MagicMock()
        manager.ensure_running = AsyncMock()
        MockManager.return_value = manager

        client = MagicMock()
        client.execute_prompt = AsyncMock(
            return_value=ExecutionResult(
                stdout="hello",
                stderr="",
                exit_code=0,
                session_id="session_123",
            )
        )
        client.meta = AsyncMock(return_value={"server_version": "0.23.6"})
        MockClient.return_value = client

        yield KimiCodeAdapter(command="kimi")


@pytest.mark.asyncio
async def test_execute_success(adapter):
    """测试正常执行场景"""
    result = await adapter.execute("/tmp/project", "fix bug")

    adapter._server_manager.ensure_running.assert_awaited_once()
    adapter._client.execute_prompt.assert_awaited_once()
    assert isinstance(result, ExecutionResult)
    assert result.stdout == "hello"
    assert result.exit_code == 0


@pytest.mark.asyncio
async def test_execute_passes_mode_flags(adapter):
    """测试 execute 正确传递模式标志"""
    flags = KimiModeFlags(plan=True, yolo=True, thinking=True)
    await adapter.execute("/tmp/project", "task", mode_flags=flags)

    call_kwargs = adapter._client.execute_prompt.call_args.kwargs
    assert call_kwargs["mode_flags"] == {
        "permission_mode": "yolo",
        "plan_mode": True,
        "thinking": "detailed",
    }


@pytest.mark.asyncio
async def test_execute_prompt_thinking_mode_overrides_flags(adapter):
    """thinking_mode=True 会覆盖 flags.thinking"""
    flags = KimiModeFlags(thinking=False)
    await adapter.execute_prompt(
        "/tmp/project", "task", mode_flags=flags, thinking_mode=True
    )

    call_kwargs = adapter._client.execute_prompt.call_args.kwargs
    assert call_kwargs["mode_flags"]["thinking"] == "detailed"


@pytest.mark.asyncio
async def test_auto_and_yolo_are_mutually_exclusive(adapter):
    """auto 和 yolo 同时开启时，auto 优先"""
    flags = KimiModeFlags(auto=True, yolo=True)
    await adapter.execute("/tmp/project", "task", mode_flags=flags)

    call_kwargs = adapter._client.execute_prompt.call_args.kwargs
    assert call_kwargs["mode_flags"]["permission_mode"] == "auto"


@pytest.mark.asyncio
async def test_version(adapter):
    """测试 version 返回 server 版本"""
    result = await adapter.version()
    assert result.stdout == "0.23.6"
    assert result.exit_code == 0


@pytest.mark.asyncio
async def test_custom_command():
    """测试自定义命令路径"""
    with (
        patch("src.adapters.kimi_code.KimiServerManager") as MockManager,
        patch("src.adapters.kimi_code.KimiServerClient") as MockClient,
    ):
        manager = MagicMock()
        manager.ensure_running = AsyncMock()
        MockManager.return_value = manager
        client = MagicMock()
        client.execute_prompt = AsyncMock(
            return_value=ExecutionResult(stdout="", stderr="", exit_code=0)
        )
        MockClient.return_value = client

        custom = KimiCodeAdapter(command="/usr/local/bin/kimi")
        await custom.execute("/tmp/project", "task")

        assert MockManager.call_args.kwargs["command"] == "/usr/local/bin/kimi"
