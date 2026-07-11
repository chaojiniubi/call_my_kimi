"""上下文管理工具

提供对话上下文管理功能，供 Agent 通过 tool calling 调用。
"""

from typing import Any

from src.agent.context_manager import ContextManager
from src.agent.memory import ConversationMemory
from src.agent.tool import Tool, ToolParameter
from src.llm.client import LLMClient


class ContextStatusTool(Tool):
    """查询当前对话上下文使用状态"""

    @property
    def name(self) -> str:
        return "context_status"

    @property
    def description(self) -> str:
        return (
            "查询当前对话的上下文使用状态，包括 token 使用量、消息数、使用率百分比。"
            "当用户询问上下文状态、记忆使用情况、对话历史长度时使用此工具。"
        )

    @property
    def parameters(self) -> list[ToolParameter]:
        return []

    def __init__(self, monitor: ContextManager, memory: ConversationMemory):
        self.monitor = monitor
        self.memory = memory

    async def execute(self, user_id: str, **kwargs: Any) -> str:
        status = self.monitor.check_agent(self.memory)
        percent = int(status.usage_percent * 100)
        return (
            f"上下文状态：\n"
            f"- 使用量：约 {percent}%（{status.current_tokens}/{status.max_tokens} tokens）\n"
            f"- 消息数：{status.message_count} 条\n"
            f"- 预警阈值：80%"
        )


class ContextCompactTool(Tool):
    """压缩对话上下文"""

    @property
    def name(self) -> str:
        return "context_compact"

    @property
    def description(self) -> str:
        return (
            "压缩对话历史，将历史消息摘要为精简版本，释放上下文空间。"
            "当用户要求压缩上下文、清理记忆、减少 token 使用，或上下文使用率超过 80% 时主动使用此工具。"
            "压缩后会保留关键信息，但可能丢失部分细节。"
        )

    @property
    def parameters(self) -> list[ToolParameter]:
        return []

    def __init__(self, monitor: ContextManager, memory: ConversationMemory, llm: LLMClient):
        self.monitor = monitor
        self.memory = memory
        self.llm = llm

    async def execute(self, user_id: str, **kwargs: Any) -> str:
        try:
            summary = await self.monitor.compact_agent(self.memory, self.llm)
            return f"已压缩对话历史。摘要：\n{summary[:500]}"
        except Exception as exc:
            return f"压缩失败：{exc}。建议发送「清空记忆」重置。"


class ContextClearTool(Tool):
    """清空对话记忆"""

    @property
    def name(self) -> str:
        return "context_clear"

    @property
    def description(self) -> str:
        return (
            "清空对话记忆，保留 system prompt。"
            "当用户要求清空记忆、重置对话、重新开始，或压缩失败时使用此工具。"
            "注意：清空后所有历史对话将丢失！"
        )

    @property
    def parameters(self) -> list[ToolParameter]:
        return []

    @property
    def is_dangerous(self) -> bool:
        return True

    def __init__(self, monitor: ContextManager, memory: ConversationMemory):
        self.monitor = monitor
        self.memory = memory

    async def execute(self, user_id: str, **kwargs: Any) -> str:
        self.monitor.clear_agent(self.memory)
        return "已清空对话记忆，system prompt 保留。可以开始新的对话了。"
