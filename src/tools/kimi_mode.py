"""Kimi 模式切换工具

提供进入 Kimi 直连模式的工具，供 Agent 通过 tool calling 调用。
"""

from typing import Any

from src.agent.tool import Tool, ToolParameter
from src.core.state import StateManager


class EnterKimiModeTool(Tool):
    """进入 Kimi 直连模式

    当用户想要直接与 Kimi Code CLI 交互时使用此工具。
    进入后，用户消息将直接转发给 Kimi Code CLI 执行。
    """

    @property
    def name(self) -> str:
        return "enter_kimi_mode"

    @property
    def description(self) -> str:
        return (
            "进入 Kimi 直连模式。当用户表达想要直接与 Kimi Code CLI 交互、"
            "绕过主 Agent 自主决策时使用。例如：'直连kimi'、'我要直接跟 kimi 说'、"
            "'让 kimi 起来干活'、'用 kimi code 直接改'等。\n"
            "参数 project 为 workspace 下的项目名。如果用户没有指定项目名，"
            "不要编造，也不要自行列出项目，直接调用本工具且不传入 project，"
            "系统会自动列出完整项目列表让用户选择。"
        )

    @property
    def parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="project",
                param_type="string",
                description="workspace 下的项目名，如 'call_my_kimi'。如果用户未指定，请勿传入。",
                required=False,
            ),
        ]

    def __init__(self, state: StateManager):
        self.state = state

    async def execute(self, user_id: str, **kwargs: Any) -> str:
        project = kwargs.get("project", "")
        if not project:
            # 通知 Orchestrator 需要让用户选择项目
            return "__NEED_PROJECT_CHOICE__"
        # 在状态中标记待进入 Kimi 模式（由 Orchestrator 真正执行进入）
        self.state.set_pending_kimi_enter(user_id, project)
        return f"准备进入 Kimi 直连模式，项目：{project}。"
