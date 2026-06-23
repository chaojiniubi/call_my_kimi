"""Kimi 版本查询工具"""

from src.adapters.base import CodeAssistantAdapter
from src.agent.tool import Tool, ToolParameter


class KimiVersionTool(Tool):
    """查看 Kimi Code CLI 版本"""

    def __init__(self, ai: CodeAssistantAdapter):
        self.ai = ai

    @property
    def name(self) -> str:
        return "kimi_version"

    @property
    def description(self) -> str:
        return "查看本地 Kimi Code CLI 的版本号"

    @property
    def parameters(self) -> list[ToolParameter]:
        return []

    async def execute(self, user_id: str, **kwargs) -> str:
        """执行版本查询"""
        result = await self.ai.version()
        if result.exit_code == 0:
            return result.stdout.strip() or result.stderr.strip() or "无法获取版本信息"
        return f"获取版本失败：{result.stderr.strip() or result.stdout.strip() or '未知错误'}"
