"""KimiCodeAdapter 单元测试

使用 mock 模拟 subprocess 调用，验证适配器行为。
"""

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.adapters.kimi_code import KimiCodeAdapter, KimiModeFlags
from src.models.message import ExecutionResult


@pytest.fixture
def adapter():
    return KimiCodeAdapter(command="kimi")


@pytest.mark.asyncio
async def test_execute_success(adapter):
    """测试正常执行场景（默认带 --yolo）"""
    mock_proc = AsyncMock()
    mock_proc.communicate.return_value = (b"hello stdout", b"hello stderr")
    mock_proc.returncode = 0

    with patch("asyncio.create_subprocess_exec", return_value=mock_proc) as mock_exec:
        result = await adapter.execute("/tmp/project", "fix bug")

    mock_exec.assert_called_once_with(
        "kimi", "-p", "fix bug",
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
async def test_execute_with_mode_flags(adapter):
    """测试模式参数正确追加"""
    mock_proc = AsyncMock()
    mock_proc.communicate.return_value = (b"", b"")
    mock_proc.returncode = 0

    flags = KimiModeFlags(plan=True, auto=True)
    with patch("asyncio.create_subprocess_exec", return_value=mock_proc) as mock_exec:
        await adapter.execute("/tmp/project", "task", mode_flags=flags)

    args = mock_exec.call_args[0]
    assert "--plan" in args
    assert "--auto" in args
    # -p prompt 模式不支持 --yolo
    assert "--yolo" not in args


@pytest.mark.asyncio
async def test_execute_prompt_parses_stream_json(adapter):
    """测试 prompt 模式解析 stream-json 最终回复"""
    stdout_lines = [
        '{"role":"assistant","tool_calls":[{"type":"function","id":"t1","function":{"name":"Bash","arguments":"{}"}}]}',
        '{"role":"tool","tool_call_id":"t1","content":"tool output"}',
        '{"role":"assistant","content":"最终答案"}',
        '{"role":"meta","type":"session.resume_hint","session_id":"s1","command":"kimi -r s1","content":"hint"}',
    ]
    mock_proc = AsyncMock()
    mock_proc.communicate.return_value = ("\n".join(stdout_lines).encode(), b"")
    mock_proc.returncode = 0

    with patch("asyncio.create_subprocess_exec", return_value=mock_proc):
        result = await adapter.execute_prompt("/tmp/project", "task")

    assert result.exit_code == 0
    assert "最终答案" in result.stdout
    assert "tool output" not in result.stdout
    assert "session.resume_hint" not in result.stdout


@pytest.mark.asyncio
async def test_execute_prompt_thinking_mode_keeps_full_output(adapter):
    """测试思考模式保留完整 stream-json 输出"""
    stdout_lines = [
        '{"role":"assistant","tool_calls":[{"type":"function","id":"t1","function":{"name":"Bash","arguments":"{}"}}]}',
        '{"role":"tool","tool_call_id":"t1","content":"tool output"}',
        '{"role":"assistant","content":"最终答案"}',
        '{"role":"meta","type":"session.resume_hint","session_id":"s1","command":"kimi -r s1"}',
    ]
    mock_proc = AsyncMock()
    mock_proc.communicate.return_value = ("\n".join(stdout_lines).encode(), b"")
    mock_proc.returncode = 0

    with patch("asyncio.create_subprocess_exec", return_value=mock_proc):
        result = await adapter.execute_prompt(
            "/tmp/project", "task", thinking_mode=True
        )

    assert result.exit_code == 0
    assert "tool output" in result.stdout
    assert "最终答案" in result.stdout
    assert result.session_id == "s1"


@pytest.mark.asyncio
async def test_execute_prompt_keeps_stderr_on_error(adapter):
    """测试 prompt 模式失败时保留 stderr"""
    mock_proc = AsyncMock()
    mock_proc.communicate.return_value = (b"", b"No model configured")
    mock_proc.returncode = 1

    with patch("asyncio.create_subprocess_exec", return_value=mock_proc):
        result = await adapter.execute_prompt("/tmp/project", "task")

    assert result.exit_code == 1
    assert "No model configured" in result.stderr


@pytest.mark.asyncio
async def test_execute_prompt_fallback_on_plain_text(adapter):
    """测试非 JSON 输出时回退到原始 stdout"""
    mock_proc = AsyncMock()
    mock_proc.communicate.return_value = (b"plain text", b"")
    mock_proc.returncode = 0

    with patch("asyncio.create_subprocess_exec", return_value=mock_proc):
        result = await adapter.execute_prompt("/tmp/project", "task")

    assert result.stdout == "plain text"


@pytest.mark.asyncio
async def test_execute_timeout(adapter):
    """测试超时场景"""
    mock_proc = AsyncMock()
    mock_proc.communicate = AsyncMock(side_effect=asyncio.TimeoutError)
    mock_proc.kill = MagicMock()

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
        "/usr/local/bin/kimi", "-p", "task",
        cwd="/tmp/project",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
