"""列出 workspace 项目工具"""

from pathlib import Path

from src.agent.tool import Tool, ToolParameter
from src.i18n import load_catalog
from src.i18n.catalog import PromptCatalog


class ListProjectsTool(Tool):
    """列出 workspace 下的项目"""

    def __init__(self, workspace: str, catalog: PromptCatalog | None = None):
        self.workspace = Path(workspace)
        self.catalog = catalog or load_catalog("zh")

    @property
    def name(self) -> str:
        return "list_projects"

    @property
    def description(self) -> str:
        return self.catalog.get("tools.list_projects.description")

    @property
    def parameters(self) -> list[ToolParameter]:
        return []

    async def execute(self, user_id: str, **kwargs) -> str:
        """执行项目列表查询"""
        if not self.workspace.exists():
            return self.catalog.get("tools.list_projects.not_found", workspace=self.workspace)
        projects = [
            p.name
            for p in self.workspace.iterdir()
            if p.is_dir() and not p.name.startswith(".")
        ]
        if not projects:
            return self.catalog.get("tools.list_projects.empty")
        lines = [self.catalog.get("tools.list_projects.prefix")]
        for name in sorted(projects):
            lines.append(f"• {name}")
        return "\n".join(lines)
