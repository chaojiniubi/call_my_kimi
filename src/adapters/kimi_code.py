"""Kimi 代码助手适配器

基于命令行调用 kimi 工具执行代码任务。
调用前如需了解 `kimi` 命令的详细用法，可读取项目运行时 skill：`skills/kimi-code.md`。
"""

import asyncio

from src.adapters.base import CodeAssistantAdapter
from src.models.message import ExecutionResult


class KimiCodeAdapter(CodeAssistantAdapter):
    """Kimi 代码助手适配器

    通过 subprocess 调用 kimi 命令行工具执行代码任务。
    """

    def __init__(self, command: str = "kimi"):
        self.command = command

    async def _run(self, *args: str, cwd: str | None = None, timeout: int = 30) -> ExecutionResult:
        """运行 kimi 子进程并返回结果

        捕获命令未找到等启动错误，避免未处理异常导致服务崩溃。
        """
        try:
            proc = await asyncio.create_subprocess_exec(
                self.command, *args,
                cwd=cwd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
        except FileNotFoundError:
            return ExecutionResult(
                stdout="",
                stderr=f"找不到命令：{self.command}，请检查 Kimi Code CLI 是否已安装并在 PATH 中。",
                exit_code=127,
            )
        except OSError as exc:
            return ExecutionResult(
                stdout="",
                stderr=f"启动 {self.command} 失败：{exc}",
                exit_code=126,
            )
        try:
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout)
        except asyncio.TimeoutError:
            proc.kill()
            await proc.wait()
            raise
        return ExecutionResult(
            stdout=stdout.decode(),
            stderr=stderr.decode(),
            exit_code=proc.returncode or 0,
        )

    async def execute(self, project_path: str, task: str, timeout: int = 600) -> ExecutionResult:
        """执行代码任务

        Args:
            project_path: 项目根目录路径
            task: 任务描述字符串
            timeout: 超时时间（秒），默认 600

        Returns:
            ExecutionResult: 包含 stdout、stderr、exit_code 的执行结果
        """
        return await self._run(task, cwd=project_path, timeout=timeout)

    async def version(self, timeout: int = 30) -> ExecutionResult:
        """获取 Kimi Code CLI 版本

        Args:
            timeout: 超时时间（秒），默认 30

        Returns:
            ExecutionResult: 包含 stdout、stderr、exit_code 的执行结果
        """
        return await self._run("--version", timeout=timeout)
