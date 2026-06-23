"""对话记忆模块

维护单用户的 LLM 对话历史，支持 system prompt、用户消息、助手消息和工具结果。
"""

from dataclasses import dataclass, field
from typing import Any, Literal


@dataclass
class ChatMessage:
    """单条聊天消息"""

    role: Literal["system", "user", "assistant", "tool"]
    content: str
    tool_calls: list[dict[str, Any]] | None = None
    tool_call_id: str | None = None
    name: str | None = None


class ConversationMemory:
    """对话记忆管理器"""

    def __init__(self, system_prompt: str = ""):
        self.messages: list[ChatMessage] = []
        if system_prompt:
            self.messages.append(ChatMessage(role="system", content=system_prompt))

    def add_user(self, content: str) -> None:
        """添加用户消息"""
        self.messages.append(ChatMessage(role="user", content=content))

    def add_assistant(
        self, content: str, tool_calls: list[dict[str, Any]] | None = None
    ) -> None:
        """添加助手消息"""
        self.messages.append(
            ChatMessage(role="assistant", content=content, tool_calls=tool_calls)
        )

    def add_tool_result(self, tool_call_id: str, name: str, result: str) -> None:
        """添加工具执行结果"""
        self.messages.append(
            ChatMessage(
                role="tool",
                content=result,
                tool_call_id=tool_call_id,
                name=name,
            )
        )

    def to_litellm_messages(self) -> list[dict[str, Any]]:
        """转换为 litellm.completion 的 messages 格式"""
        msgs: list[dict[str, Any]] = []
        for m in self.messages:
            msg: dict[str, Any] = {"role": m.role, "content": m.content}
            if m.tool_calls:
                msg["tool_calls"] = m.tool_calls
            if m.tool_call_id:
                msg["tool_call_id"] = m.tool_call_id
            if m.name:
                msg["name"] = m.name
            msgs.append(msg)
        return msgs

    def clear(self) -> None:
        """清空对话，保留 system prompt"""
        system = None
        if self.messages and self.messages[0].role == "system":
            system = self.messages[0]
        self.messages = [system] if system else []
