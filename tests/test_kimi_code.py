"""KimiCodeAdapter 单元测试

使用 mock 模拟 subprocess 调用，验证适配器行为。
"""

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.adapters.kimi_code import KimiCodeAdapter
from src.models.message import ExecutionResult


@pytest.fixture
def adapter():
    return KimiCodeAdapter(command="kimi")


@pytest.mark.asyncio
async def test_execute_success(adapter):
    """测试正常执行场景"""
    mock_proc = AsyncMock()
    mock_proc.communicate.return_value = (b"hello stdout", b"hello stderr")
    mock_proc.returncode = 0

    with patch("asyncio.create_subprocess_exec", return_value=mock_proc) as mock_exec:
        result = await adapter.execute("/tmp/project", "fix bug")

    mock_exec.assert_called_once_with(
        "kimi", "fix bug",
        cwd="/tmp/project",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    assert isinstance(result, ExecutionResult)
    assert result.stdout == "hello stdout"
    assert result.stderr == "hello stderr"
    assert result.exit_code == 0


@pytest.mark.asyncio
async def test_execute_failure(adapter):
    """测试命令返回非零退出码"""
    mock_proc = AsyncMock()
    mock_proc.communicate.return_value = (b"", b"error occurred")
    mock_proc.returncode = 1

    with patch("asyncio.create_subprocess_exec", return_value=mock_proc):
        result = await adapter.execute("/tmp/project", "bad task")

    assert result.stdout == ""
    assert result.stderr == "error occurred"
    assert result.exit_code == 1


@pytest.mark.asyncio
async def test_execute_timeout(adapter):
    """测试超时场景"""
    mock_proc = AsyncMock()
    mock_proc.communicate = AsyncMock(side_effect=asyncio.TimeoutError)

    with patch("asyncio.create_subprocess_exec", return_value=mock_proc):
        with pytest.raises(asyncio.TimeoutError):
            await adapter.execute("/tmp/project", "slow task", timeout=1)


@pytest.mark.asyncio
async def test_custom_command():
    """测试自定义命令路径"""
    custom_adapter = KimiCodeAdapter(command="/usr/local/bin/kimi")
    mock_proc = AsyncMock()
    mock_proc.communicate.return_value = (b"", b"")
    mock_proc.returncode = 0

    with patch("asyncio.create_subprocess_exec", return_value=mock_proc) as mock_exec:
        await custom_adapter.execute("/tmp/project", "task")

    mock_exec.assert_called_once_with(
        "/usr/local/bin/kimi", "task",
        cwd="/tmp/project",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
