"""Agent 框架包

提供轻量 ReAct/Tool-calling Agent 的核心抽象。
"""

from src.agent.agent import Agent, AgentResult
from src.agent.confirmation import UserConfirmation
from src.agent.memory import ConversationMemory
from src.agent.registry import ToolRegistry
from src.agent.tool import Tool, ToolParameter, ToolSchema

__all__ = [
    "Agent",
    "AgentResult",
    "ConversationMemory",
    "Tool",
    "ToolParameter",
    "ToolRegistry",
    "ToolSchema",
    "UserConfirmation",
]
