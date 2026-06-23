"""工具注册表模块

管理所有 Tool 实例，为 Agent 提供 schema 集合和按名执行能力。
"""

from typing import Any

from src.agent.tool import Tool


class ToolRegistry:
    """工具注册表"""

    def __init__(self):
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        """注册工具"""
        if tool.name in self._tools:
            raise ValueError(f"工具 {tool.name} 已注册")
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool:
        """按名称获取工具"""
        if name not in self._tools:
            raise KeyError(f"未找到工具：{name}")
        return self._tools[name]

    def get_schemas(self) -> list[dict[str, Any]]:
        """返回所有工具的 litellm schema"""
        return [tool.to_litellm_schema() for tool in self._tools.values()]

    async def execute(self, name: str, user_id: str, arguments: dict[str, Any]) -> str:
        """按名称执行工具"""
        tool = self.get(name)
        return await tool.execute(user_id=user_id, **arguments)

    def __contains__(self, name: str) -> bool:
        return name in self._tools

    def __len__(self) -> int:
        return len(self._tools)
