"""帮助信息工具"""

from src.agent.tool import Tool, ToolParameter
from src.i18n import load_catalog
from src.i18n.catalog import PromptCatalog


class HelpInfoTool(Tool):
    """返回系统帮助信息"""

    def __init__(self, catalog: PromptCatalog | None = None):
        self.catalog = catalog or load_catalog("zh")

    @property
    def name(self) -> str:
        return "help_info"

    @property
    def description(self) -> str:
        return self.catalog.get("tools.help_info.description")

    @property
    def parameters(self) -> list[ToolParameter]:
        return []

    async def execute(self, user_id: str, **kwargs) -> str:
        """返回帮助文本"""
        return self.catalog.get("tools.help_info.text")
