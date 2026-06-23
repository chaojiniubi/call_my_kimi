"""列出 workspace 项目工具"""

from pathlib import Path

from src.agent.tool import Tool, ToolParameter


class ListProjectsTool(Tool):
    """列出 workspace 下的项目"""

    def __init__(self, workspace: str):
        self.workspace = Path(workspace)

    @property
    def name(self) -> str:
        return "list_projects"

    @property
    def description(self) -> str:
        return "列出 workspace 目录下所有可用项目"

    @property
    def parameters(self) -> list[ToolParameter]:
        return []

    async def execute(self, user_id: str, **kwargs) -> str:
        """执行项目列表查询"""
        if not self.workspace.exists():
            return f"workspace 不存在：{self.workspace}"
        projects = [
            p.name
            for p in self.workspace.iterdir()
            if p.is_dir() and not p.name.startswith(".")
        ]
        if not projects:
            return "workspace 下暂无项目。"
        return "可用项目：\n" + "\n".join(f"• {name}" for name in sorted(projects))
