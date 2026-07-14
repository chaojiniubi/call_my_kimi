"""上下文管理工具

提供对话上下文管理功能，供 Agent 通过 tool calling 调用。
"""

from typing import Any

from src.agent.context_manager import ContextManager
from src.agent.memory import ConversationMemory
from src.agent.tool import Tool, ToolParameter
from src.i18n import load_catalog
from src.i18n.catalog import PromptCatalog
from src.llm.client import LLMClient


class ContextStatusTool(Tool):
    """查询当前对话上下文使用状态"""

    def __init__(
        self,
        monitor: ContextManager,
        memory: ConversationMemory,
        catalog: PromptCatalog | None = None,
    ):
        self.monitor = monitor
        self.memory = memory
        self.catalog = catalog or load_catalog("zh")

    @property
    def name(self) -> str:
        return "context_status"

    @property
    def description(self) -> str:
        return self.catalog.get("tools.context_status.description")

    @property
    def parameters(self) -> list[ToolParameter]:
        return []

    async def execute(self, user_id: str, **kwargs: Any) -> str:
        status = self.monitor.check_agent(self.memory)
        percent = int(status.usage_percent * 100)
        return self.catalog.get(
            "tools.context_status.result",
            percent=percent,
            current_tokens=status.current_tokens,
            max_tokens=status.max_tokens,
            message_count=status.message_count,
        )


class ContextCompactTool(Tool):
    """压缩对话上下文"""

    def __init__(
        self,
        monitor: ContextManager,
        memory: ConversationMemory,
        llm: LLMClient,
        catalog: PromptCatalog | None = None,
    ):
        self.monitor = monitor
        self.memory = memory
        self.llm = llm
        self.catalog = catalog or load_catalog("zh")

    @property
    def name(self) -> str:
        return "context_compact"

    @property
    def description(self) -> str:
        return self.catalog.get("tools.context_compact.description")

    @property
    def parameters(self) -> list[ToolParameter]:
        return []

    @property
    def is_dangerous(self) -> bool:
        return True

    @property
    def dangerous_description(self) -> str:
        return self.catalog.get("tools.context_compact.is_dangerous_hint")

    async def execute(self, user_id: str, **kwargs: Any) -> str:
        try:
            summary = await self.monitor.compact_agent(self.memory, self.llm)
            return self.catalog.get("tools.context_compact.result", summary=summary[:500])
        except Exception as exc:
            return self.catalog.get("tools.context_compact.failed", exc=exc)


class ContextClearTool(Tool):
    """清空对话记忆"""

    def __init__(
        self,
        monitor: ContextManager,
        memory: ConversationMemory,
        catalog: PromptCatalog | None = None,
    ):
        self.monitor = monitor
        self.memory = memory
        self.catalog = catalog or load_catalog("zh")

    @property
    def name(self) -> str:
        return "context_clear"

    @property
    def description(self) -> str:
        return self.catalog.get("tools.context_clear.description")

    @property
    def parameters(self) -> list[ToolParameter]:
        return []

    @property
    def is_dangerous(self) -> bool:
        return True

    @property
    def dangerous_description(self) -> str:
        return self.catalog.get("tools.context_clear.is_dangerous_hint")

    async def execute(self, user_id: str, **kwargs: Any) -> str:
        self.monitor.clear_agent(self.memory)
        return self.catalog.get("tools.context_clear.result")
