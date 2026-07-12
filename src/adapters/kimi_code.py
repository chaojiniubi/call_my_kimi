"""Kimi 代码助手适配器

基于命令行调用 kimi 工具执行代码任务。
调用前如需了解 `kimi` 命令的详细用法，可读取项目运行时 skill：`skills/kimi-code.md`。
"""

import asyncio
import json
from dataclasses import dataclass

from src.adapters.base import CodeAssistantAdapter
from src.models.message import ExecutionResult


@dataclass
class KimiModeFlags:
    """Kimi CLI 模式开关集合

    对应 Kimi Code CLI 的权限/执行模式参数：
    - yolo: --yolo（自动批准普通工具调用）
    - plan: --plan（先规划再执行）
    - auto: --auto（完全自动，不再提问）
    """

    yolo: bool = False  # -p prompt 模式不支持 --yolo，仅用于交互式 TUI
    plan: bool = False
    auto: bool = False


class KimiCodeAdapter(CodeAssistantAdapter):
    """Kimi 代码助手适配器

    通过 subprocess 调用 kimi 命令行工具执行代码任务。
    支持会话恢复（--continue / -r session_id）。
    """

    def __init__(self, command: str = "kimi"):
        self.command = command

    async def _run(
        self,
        *args: str,
        cwd: str | None = None,
        timeout: int = 30,
    ) -> ExecutionResult:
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

    def _build_args(
        self,
        prompt: str,
        session_id: str | None = None,
        use_continue: bool = False,
        output_format: str | None = None,
        mode_flags: KimiModeFlags | None = None,
    ) -> list[str]:
        """构建 kimi 命令参数

        Args:
            prompt: 用户提示
            session_id: 指定恢复的会话 ID（-r）
            use_continue: 是否使用 --continue 继续当前目录的上一个会话
            output_format: 输出格式（stream-json 或 None）
            mode_flags: 模式开关（yolo/plan/auto），None 时使用默认（YOLO 开启）

        Returns:
            命令参数列表
        """
        flags = mode_flags if mode_flags is not None else KimiModeFlags()

        args = ["-p", prompt]

        if session_id:
            args = ["-r", session_id] + args
        elif use_continue:
            args = ["-C"] + args

        # 注意：--yolo 只能用于交互式 TUI，不能与 --prompt/-p 组合。
        # 当前所有调用均为 -p 非交互模式，因此忽略 yolo 标志。
        if flags.plan:
            args.append("--plan")
        if flags.auto:
            args.append("--auto")

        if output_format:
            args.extend(["--output-format", output_format])

        return args

    async def execute(
        self,
        project_path: str,
        task: str,
        session_id: str | None = None,
        use_continue: bool = False,
        mode_flags: KimiModeFlags | None = None,
        timeout: int = 600,
    ) -> ExecutionResult:
        """执行代码任务

        Args:
            project_path: 项目根目录路径
            task: 任务描述字符串
            session_id: 恢复指定会话 ID
            use_continue: 继续当前目录的上一个会话
            mode_flags: 模式开关（yolo/plan/auto），None 时使用默认
            timeout: 超时时间（秒），默认 600

        Returns:
            ExecutionResult: 包含 stdout、stderr、exit_code 的执行结果
        """
        args = self._build_args(task, session_id, use_continue, mode_flags=mode_flags)
        return await self._run(*args, cwd=project_path, timeout=timeout)

    async def execute_prompt(
        self,
        project_path: str,
        task: str,
        session_id: str | None = None,
        use_continue: bool = False,
        mode_flags: KimiModeFlags | None = None,
        thinking_mode: bool = False,
        timeout: int = 600,
    ) -> ExecutionResult:
        """以 prompt 模式执行，并尝试返回最终回复

        使用 `--output-format stream-json` 获取结构化输出。
        - thinking_mode=False（默认）：只提取 role=assistant 的最终 content，
          过滤 tool_calls、meta 和中间思考内容。
        - thinking_mode=True：保留完整 stream-json 输出（包括工具调用、中间
          结果等），方便用户查看完整推理过程。

        Args:
            project_path: 项目根目录路径
            task: 任务描述字符串
            session_id: 指定恢复的会话 ID
            use_continue: 继续当前目录的上一个会话
            mode_flags: 模式开关（yolo/plan/auto），None 时使用默认
            thinking_mode: 是否展示完整思考/工具过程
            timeout: 超时时间（秒），默认 600

        Returns:
            ExecutionResult: stdout 为解析后的回复，stderr 保留原样
        """
        args = self._build_args(
            task, session_id, use_continue,
            output_format="stream-json",
            mode_flags=mode_flags,
        )
        result = await self._run(*args, cwd=project_path, timeout=timeout)
        if result.exit_code != 0:
            return result

        # 思考模式：保留完整输出，仅提取 session_id
        if thinking_mode:
            extracted_sid: str | None = None
            for line in result.stdout.splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    data = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if (
                    data.get("role") == "meta"
                    and data.get("type") == "session.resume_hint"
                    and isinstance(data.get("session_id"), str)
                ):
                    extracted_sid = data["session_id"]
            return ExecutionResult(
                stdout=result.stdout,
                stderr=result.stderr,
                exit_code=result.exit_code,
                session_id=extracted_sid,
            )

        # 非思考模式：过滤出最终 assistant content
        contents: list[str] = []
        extracted_sid: str | None = None
        for line in result.stdout.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                data = json.loads(line)
            except json.JSONDecodeError:
                continue
            if data.get("role") == "assistant" and isinstance(data.get("content"), str):
                contents.append(data["content"])
            elif (
                data.get("role") == "meta"
                and data.get("type") == "session.resume_hint"
                and isinstance(data.get("session_id"), str)
            ):
                extracted_sid = data["session_id"]

        final_output = "\n\n".join(contents) if contents else result.stdout
        return ExecutionResult(
            stdout=final_output,
            stderr=result.stderr,
            exit_code=result.exit_code,
            session_id=extracted_sid,
        )

    async def version(self, timeout: int = 30) -> ExecutionResult:
        """获取 Kimi Code CLI 版本

        Args:
            timeout: 超时时间（秒），默认 30

        Returns:
            ExecutionResult: 包含 stdout、stderr、exit_code 的执行结果
        """
        return await self._run("--version", timeout=timeout)
