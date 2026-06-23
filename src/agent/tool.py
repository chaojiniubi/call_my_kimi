"""Agent 工具抽象模块

定义所有工具必须实现的接口，以及工具参数和 schema 的通用结构。
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass
class ToolParameter:
    """工具参数定义"""

    name: str
    param_type: str
    description: str
    required: bool = True
    enum: list[str] | None = None


@dataclass
class ToolSchema:
    """工具 Schema 内部表示"""

    name: str
    description: str
    parameters: list[ToolParameter]


class Tool(ABC):
    """Agent 工具抽象基类

    每个具体能力封装为一个 Tool，供 LLM 通过 tool calling 调用。
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """工具唯一标识名（LLM 可见）"""
        ...

    @property
    @abstractmethod
    def description(self) -> str:
        """工具功能描述（LLM 可见）"""
        ...

    @property
    @abstractmethod
    def parameters(self) -> list[ToolParameter]:
        """工具参数定义列表"""
        ...

    @property
    def is_dangerous(self) -> bool:
        """是否为危险操作，需要用户确认"""
        return False

    @abstractmethod
    async def execute(self, user_id: str, **kwargs: Any) -> str:
        """执行工具逻辑，返回字符串结果供 LLM 或用户消费

        Args:
            user_id: 当前用户标识
            **kwargs: LLM 生成的工具参数
        """
        ...

    def to_litellm_schema(self) -> dict[str, Any]:
        """转换为 litellm.completion 可用的 tools 参数格式"""
        properties = {}
        for p in self.parameters:
            prop: dict[str, Any] = {
                "type": p.param_type,
                "description": p.description,
            }
            if p.enum is not None:
                prop["enum"] = p.enum
            properties[p.name] = prop

        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": properties,
                    "required": [p.name for p in self.parameters if p.required],
                },
            },
        }

    def get_schema(self) -> ToolSchema:
        """返回内部 ToolSchema 表示"""
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters=self.parameters,
        )
