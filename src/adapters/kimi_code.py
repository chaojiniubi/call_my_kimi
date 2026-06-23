"""Kimi 代码助手适配器

基于命令行调用 kimi 工具执行代码任务。
调用前如需了解 `kimi` 命令的详细用法，可读取项目运行时 skill：`skills/kimi-code.md`。
"""

import asyncio
import json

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
        return await self._run("-p", task, cwd=project_path, timeout=timeout)

    async def execute_prompt(self, project_path: str, task: str, timeout: int = 600) -> ExecutionResult:
        """以 prompt 模式执行，并尝试返回最终回复（过滤思考过程）

        使用 `--output-format stream-json` 获取结构化输出，解析出
        role=assistant 且包含 content 的片段，忽略 tool_calls、meta
        和中间思考内容。

        Args:
            project_path: 项目根目录路径
            task: 任务描述字符串
            timeout: 超时时间（秒），默认 600

        Returns:
            ExecutionResult: stdout 为解析后的最终回复，stderr 保留原样
        """
        result = await self._run(
            "-p", task, "--output-format", "stream-json",
            cwd=project_path, timeout=timeout,
        )
        if result.exit_code != 0:
            return result

        contents: list[str] = []
        for line in result.stdout.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                data = json.loads(line)
            except json.JSONDecodeError:
                # stream-json 中可能夹杂工具 stdout 等非 JSON 行，忽略
                continue
            if data.get("role") == "assistant" and isinstance(data.get("content"), str):
                contents.append(data["content"])

        final_output = "\n\n".join(contents) if contents else result.stdout
        return ExecutionResult(
            stdout=final_output,
            stderr=result.stderr,
            exit_code=result.exit_code,
        )

    async def version(self, timeout: int = 30) -> ExecutionResult:
        """获取 Kimi Code CLI 版本

        Args:
            timeout: 超时时间（秒），默认 30

        Returns:
            ExecutionResult: 包含 stdout、stderr、exit_code 的执行结果
        """
        return await self._run("--version", timeout=timeout)
