"""Git 状态查询工具"""

from pathlib import Path

from src.agent.tool import Tool, ToolParameter
from src.core.git import GitOperator
from src.core.state import StateManager


class GitStatusTool(Tool):
    """查看指定项目的 git 状态"""

    def __init__(self, git: GitOperator, state: StateManager, workspace: str):
        self.git = git
        self.state = state
        self.workspace = Path(workspace)

    @property
    def name(self) -> str:
        return "git_status"

    @property
    def description(self) -> str:
        return "查看 workspace 中指定项目的 git 状态。如果不指定项目名，则查看最近操作的项目。"

    @property
    def parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="project",
                param_type="string",
                description="项目名称，对应 workspace 下的目录名。可选。",
                required=False,
            ),
        ]

    async def execute(self, user_id: str, **kwargs) -> str:
        """执行 git status"""
        project = kwargs.get("project") or ""
        path = self._resolve_path(user_id, project)
        if path is None:
            return "未指定项目，也没有最近操作的项目。"
        if not path.exists():
            return f"项目未找到：{path.name}"
        try:
            status = await self.git.status(path)
            return status or "工作区干净，无改动。"
        except Exception as exc:
            return f"查询 git 状态失败：{exc}"

    def _resolve_path(self, user_id: str, project: str) -> Path | None:
        """解析项目路径"""
        if project:
            return self.workspace / project
        last = self.state.get_last_project(user_id)
        return Path(last) if last else None
