"""Kimi 代码助手适配器

基于命令行调用 kimi 工具执行代码任务。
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

    async def execute(self, project_path: str, task: str, timeout: int = 600) -> ExecutionResult:
        """执行代码任务

        Args:
            project_path: 项目根目录路径
            task: 任务描述字符串
            timeout: 超时时间（秒），默认 600

        Returns:
            ExecutionResult: 包含 stdout、stderr、exit_code 的执行结果
        """
        proc = await asyncio.create_subprocess_exec(
            self.command, task,
            cwd=project_path,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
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
