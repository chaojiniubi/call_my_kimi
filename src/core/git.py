"""Git 操作模块

提供异步 GitOperator 用于执行常见 Git 命令。
"""

import asyncio
from pathlib import Path


class GitOperator:
    """Git 操作器

    封装常用 Git 命令的异步执行，包括 status、diff、push。
    """

    async def _run(self, path: Path, *args: str) -> tuple[int, str, str]:
        """在指定路径下异步执行 git 命令。

        Args:
            path: 执行命令的工作目录。
            *args: 传递给 git 命令的参数。

        Returns:
            (returncode, stdout, stderr) 三元组。
        """
        proc = await asyncio.create_subprocess_exec(
            "git",
            *args,
            cwd=path,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        out, err = await proc.communicate()
        return proc.returncode or 0, out.decode(), err.decode()

    async def status(self, path: Path) -> str:
        """获取 git status --short 的输出字符串。"""
        return (await self._run(path, "status", "--short"))[1]

    async def diff(self, path: Path) -> str:
        """获取 git diff 的输出字符串。"""
        return (await self._run(path, "diff"))[1]

    async def push(self, path: Path) -> tuple[int, str, str]:
        """执行 git push，返回完整 (returncode, stdout, stderr)。"""
        return await self._run(path, "push")
