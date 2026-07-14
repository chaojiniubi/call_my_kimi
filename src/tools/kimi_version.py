"""Kimi 版本查询工具"""

from src.adapters.base import CodeAssistantAdapter
from src.agent.tool import Tool, ToolParameter
from src.i18n import load_catalog
from src.i18n.catalog import PromptCatalog


class KimiVersionTool(Tool):
    """查看 Kimi Code CLI 版本"""

    def __init__(
        self,
        ai: CodeAssistantAdapter,
        catalog: PromptCatalog | None = None,
    ):
        self.ai = ai
        self.catalog = catalog or load_catalog("zh")

    @property
    def name(self) -> str:
        return "kimi_version"

    @property
    def description(self) -> str:
        return self.catalog.get("tools.kimi_version.description")

    @property
    def parameters(self) -> list[ToolParameter]:
        return []

    async def execute(self, user_id: str, **kwargs) -> str:
        """执行版本查询"""
        result = await self.ai.version()
        if result.exit_code == 0:
            version = result.stdout.strip() or result.stderr.strip()
            if version:
                return self.catalog.get("tools.kimi_version.result_prefix") + version
            return self.catalog.get("tools.kimi_version.not_available", reason="")
        return self.catalog.get(
            "tools.kimi_version.not_available",
            reason=result.stderr.strip() or result.stdout.strip() or self.catalog.get("orchestrator.unknown_error"),
        )
