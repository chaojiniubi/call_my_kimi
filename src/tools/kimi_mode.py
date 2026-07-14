"""Kimi 模式切换工具

提供进入 Kimi 直连模式的工具，供 Agent 通过 tool calling 调用。
"""

from pathlib import Path
from typing import Any

from src.agent.tool import Tool, ToolParameter
from src.core.state import StateManager
from src.i18n import load_catalog
from src.i18n.catalog import PromptCatalog


class EnterKimiModeTool(Tool):
    """进入 Kimi 直连模式

    当用户想要直接与 Kimi Code CLI 交互时使用此工具。
    进入后，用户消息将直接转发给 Kimi Code CLI 执行。
    """

    def __init__(
        self,
        state: StateManager,
        workspace: str,
        catalog: PromptCatalog | None = None,
    ):
        self.state = state
        self.workspace = Path(workspace)
        self.catalog = catalog or load_catalog("zh")

    @property
    def name(self) -> str:
        return "enter_kimi_mode"

    @property
    def description(self) -> str:
        return self.catalog.get("tools.enter_kimi_mode.description")

    @property
    def parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="project",
                param_type="string",
                description=self.catalog.get("tools.enter_kimi_mode.params.project"),
                required=False,
            ),
        ]

    async def execute(self, user_id: str, **kwargs: Any) -> str:
        project = kwargs.get("project", "")
        if not project:
            # 通知 Orchestrator 需要让用户选择项目
            return "__NEED_PROJECT_CHOICE__"
        path = self.workspace / project
        if not path.exists() or not path.is_dir():
            available = sorted(
                p.name
                for p in self.workspace.iterdir()
                if p.is_dir() and not p.name.startswith(".")
            )
            projects_text = (
                "\n".join(f"• {name}" for name in available)
                or self.catalog.get("tools.list_projects.empty")
            )
            return self.catalog.get(
                "tools.enter_kimi_mode.project_not_found",
                project=project,
                projects=projects_text,
            )
        # 在状态中标记待进入 Kimi 模式（由 Orchestrator 真正执行进入）
        self.state.set_pending_kimi_enter(user_id, project)
        return self.catalog.get("tools.enter_kimi_mode.ready", project=project)
