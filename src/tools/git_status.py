"""Git 状态查询工具"""

from pathlib import Path

from src.agent.tool import Tool, ToolParameter
from src.core.git import GitOperator
from src.core.state import StateManager
from src.i18n import load_catalog
from src.i18n.catalog import PromptCatalog
from src.utils.security import resolve_workspace_path, SecurityError


class GitStatusTool(Tool):
    """查看指定项目的 git 状态"""

    def __init__(
        self,
        git: GitOperator,
        state: StateManager,
        workspace: str,
        catalog: PromptCatalog | None = None,
    ):
        self.git = git
        self.state = state
        self.workspace = Path(workspace)
        self.catalog = catalog or load_catalog("zh")

    @property
    def name(self) -> str:
        return "git_status"

    @property
    def description(self) -> str:
        return self.catalog.get("tools.git_status.description")

    @property
    def parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="project",
                param_type="string",
                description=self.catalog.get("tools.git_status.params.project"),
                required=False,
            ),
        ]

    async def execute(self, user_id: str, **kwargs) -> str:
        """执行 git status"""
        project = kwargs.get("project") or ""
        path = self._resolve_path(user_id, project)
        if path is None:
            return self.catalog.get("tools.git_status.no_project")
        if not path.exists():
            return self.catalog.get("tools.git_status.project_not_found", project=path.name)
        try:
            status = await self.git.status(path)
            return status or self.catalog.get("tools.git_status.clean")
        except Exception as exc:
            return self.catalog.get("tools.git_status.failed", exc=exc)

    def _resolve_path(self, user_id: str, project: str) -> Path | None:
        """解析项目路径"""
        if project:
            try:
                return resolve_workspace_path(str(self.workspace), project)
            except SecurityError:
                return None
        last = self.state.get_last_project(user_id)
        if not last:
            return None
        try:
            return resolve_workspace_path(str(self.workspace), last)
        except SecurityError:
            return None
