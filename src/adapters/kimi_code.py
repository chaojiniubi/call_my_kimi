"""Kimi 代码助手适配器

基于本地 Kimi Code Server（REST API）执行代码任务。
服务端通过 `kimi server run --keep-alive --dangerous-bypass-auth` 启动后，
提供完整的模式支持：思考、计划、YOLO / Auto 权限模式等。

调用前如需了解 `kimi` 命令的详细用法，可读取项目运行时 skill：`skills/kimi-code.md`。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.adapters.base import CodeAssistantAdapter
from src.adapters.kimi_server_client import KimiServerClient
from src.adapters.kimi_server_manager import KimiServerManager
from src.models.message import ExecutionResult


@dataclass
class KimiModeFlags:
    """Kimi 执行模式开关集合

    对应 Kimi Code Server 的 agent_config / prompt overrides：
    - yolo: permission_mode='yolo'，自动批准普通工具调用
    - auto: permission_mode='auto'，完全自动
    - plan: plan_mode=True，先规划再执行
    - thinking: thinking='detailed'，展示完整思考过程
    """

    yolo: bool = False
    auto: bool = False
    plan: bool = False
    thinking: bool = False


class KimiCodeAdapter(CodeAssistantAdapter):
    """Kimi 代码助手适配器

    通过本地 Kimi Code Server 的 REST API 执行代码任务。
    支持会话恢复（session_id）和多种执行模式。
    """

    def __init__(self, command: str = "kimi") -> None:
        self.command = command
        self._server_manager = KimiServerManager(command=command)
        self._client = KimiServerClient()

    async def _ensure_server(self) -> None:
        await self._server_manager.ensure_running()

    def _build_mode_flags(self, flags: KimiModeFlags | None) -> dict[str, Any]:
        """将模式标志转换为 Kimi Server agent_config / prompt overrides"""
        flags = flags or KimiModeFlags()
        mode: str = "manual"
        # auto 比 yolo 更强，优先判断
        if flags.auto:
            mode = "auto"
        elif flags.yolo:
            mode = "yolo"
        return {
            "permission_mode": mode,
            "plan_mode": flags.plan,
            "thinking": "detailed" if flags.thinking else "none",
        }

    async def execute(
        self,
        project_path: str,
        task: str,
        session_id: str | None = None,
        use_continue: bool = False,
        mode_flags: KimiModeFlags | None = None,
        timeout: int = 600,
    ) -> ExecutionResult:
        """执行代码任务并返回最终回复

        Args:
            project_path: 项目根目录路径
            task: 任务描述字符串
            session_id: 恢复指定会话 ID
            use_continue: 继续当前目录的上一个会话（当前通过 session_id 复用实现）
            mode_flags: 模式开关（yolo/auto/plan/thinking）
            timeout: 超时时间（秒），默认 600

        Returns:
            ExecutionResult: 包含 stdout、stderr、exit_code 的执行结果
        """
        return await self.execute_prompt(
            project_path=project_path,
            task=task,
            session_id=session_id,
            use_continue=use_continue,
            mode_flags=mode_flags,
            thinking_mode=False,
            timeout=timeout,
        )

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
        """以 prompt 模式执行，并返回最终回复

        Args:
            project_path: 项目根目录路径
            task: 任务描述字符串
            session_id: 恢复指定会话 ID
            use_continue: 继续当前目录的上一个会话
            mode_flags: 模式开关（yolo/auto/plan/thinking）
            thinking_mode: 是否展示完整思考/工具过程
            timeout: 超时时间（秒），默认 600

        Returns:
            ExecutionResult: stdout 为解析后的回复，stderr 保留原样
        """
        await self._ensure_server()

        flags = mode_flags or KimiModeFlags()
        # thinking_mode 参数可以覆盖 flags.thinking
        if thinking_mode:
            flags.thinking = True

        mode_overrides = self._build_mode_flags(flags)
        return await self._client.execute_prompt(
            project_path=project_path,
            task=task,
            session_id=session_id,
            mode_flags=mode_overrides,
            thinking_mode=thinking_mode,
            timeout=timeout,
        )

    async def version(self, timeout: int = 30) -> ExecutionResult:
        """获取 Kimi Code CLI 版本"""
        await self._ensure_server()
        try:
            meta = await self._client.meta()
            return ExecutionResult(
                stdout=meta.get("server_version", "unknown"),
                stderr="",
                exit_code=0,
            )
        except Exception as exc:
            return ExecutionResult(
                stdout="",
                stderr=str(exc),
                exit_code=1,
            )
