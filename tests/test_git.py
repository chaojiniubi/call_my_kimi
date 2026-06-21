"""GitOperator 测试

使用 mock 验证 GitOperator 的异步命令调用行为，
确保 status、diff、push 正确调用 subprocess 并返回预期结果。
"""

import asyncio
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.core.git import GitOperator


@pytest.fixture
def git():
    """提供 GitOperator 实例"""
    return GitOperator()


@pytest.fixture
def fake_path():
    """提供测试用的 Path"""
    return Path("/tmp/fake-repo")


@pytest.mark.asyncio
async def test_status(git, fake_path):
    """测试 status 调用 git status --short 并返回 stdout"""
    mock_proc = AsyncMock()
    mock_proc.returncode = 0
    mock_proc.communicate = AsyncMock(return_value=(b" M src/core/git.py\n", b""))

    with patch("asyncio.create_subprocess_exec", return_value=mock_proc) as mock_exec:
        result = await git.status(fake_path)

    mock_exec.assert_called_once_with(
        "git", "status", "--short", cwd=fake_path, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
    )
    assert result == " M src/core/git.py\n"


@pytest.mark.asyncio
async def test_diff(git, fake_path):
    """测试 diff 调用 git diff 并返回 stdout"""
    mock_proc = AsyncMock()
    mock_proc.returncode = 0
    mock_proc.communicate = AsyncMock(return_value=(b"diff --git a/src/core/git.py b/src/core/git.py\n", b""))

    with patch("asyncio.create_subprocess_exec", return_value=mock_proc) as mock_exec:
        result = await git.diff(fake_path)

    mock_exec.assert_called_once_with(
        "git", "diff", cwd=fake_path, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
    )
    assert result == "diff --git a/src/core/git.py b/src/core/git.py\n"


@pytest.mark.asyncio
async def test_push(git, fake_path):
    """测试 push 调用 git push 并返回完整三元组"""
    mock_proc = AsyncMock()
    mock_proc.returncode = 0
    mock_proc.communicate = AsyncMock(return_value=(b"Everything up-to-date\n", b""))

    with patch("asyncio.create_subprocess_exec", return_value=mock_proc) as mock_exec:
        code, out, err = await git.push(fake_path)

    mock_exec.assert_called_once_with(
        "git", "push", cwd=fake_path, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
    )
    assert code == 0
    assert out == "Everything up-to-date\n"
    assert err == ""


@pytest.mark.asyncio
async def test_push_failure(git, fake_path):
    """测试 push 失败时返回非零 returncode 和 stderr"""
    mock_proc = AsyncMock()
    mock_proc.returncode = 1
    mock_proc.communicate = AsyncMock(return_value=(b"", b"fatal: unable to access\n"))

    with patch("asyncio.create_subprocess_exec", return_value=mock_proc) as mock_exec:
        code, out, err = await git.push(fake_path)

    assert code == 1
    assert out == ""
    assert err == "fatal: unable to access\n"
    mock_exec.assert_called_once()


@pytest.mark.asyncio
async def test_run_none_returncode(git, fake_path):
    """测试 _run 在 returncode 为 None 时回退到 0"""
    mock_proc = AsyncMock()
    mock_proc.returncode = None
    mock_proc.communicate = AsyncMock(return_value=(b"ok", b""))

    with patch("asyncio.create_subprocess_exec", return_value=mock_proc):
        code, out, err = await git._run(fake_path, "log", "-1")

    assert code == 0
    assert out == "ok"
    assert err == ""
