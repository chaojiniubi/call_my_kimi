"""Agent 核心模块

实现轻量 ReAct/Tool-calling 执行循环。
"""

import json
from dataclasses import dataclass
from typing import Any

from loguru import logger

from src.agent.confirmation import UserConfirmation
from src.agent.memory import ConversationMemory
from src.agent.registry import ToolRegistry
from src.i18n import load_catalog
from src.i18n.catalog import PromptCatalog
from src.llm.client import LLMClient


@dataclass
class AgentResult:
    """Agent 执行结果"""

    text: str
    requires_confirmation: bool = False
    pending_tool: str | None = None


class Agent:
    """轻量 ReAct Agent"""

    def __init__(
        self,
        llm: LLMClient,
        tools: ToolRegistry,
        memory: ConversationMemory,
        confirmation: UserConfirmation,
        max_iterations: int = 5,
        catalog: PromptCatalog | None = None,
    ):
        self.llm = llm
        self.tools = tools
        self.memory = memory
        self.confirmation = confirmation
        self.max_iterations = max_iterations
        self.catalog = catalog or load_catalog("zh")

    async def run(self, user_input: str, user_id: str) -> AgentResult:
        """执行 Agent 循环

        Args:
            user_input: 用户输入文本
            user_id: 用户标识

        Returns:
            AgentResult: 包含回复文本和确认状态
        """
        # 1. 处理 pending 确认
        approval = self.confirmation.check(user_id, user_input)
        if approval is not None:
            return await self._handle_confirmation(user_id, user_input, approval)

        # 2. 将用户输入加入记忆
        self.memory.add_user(user_input)

        # 3. ReAct 循环
        for iteration in range(self.max_iterations):
            logger.debug(f"Agent 迭代 {iteration + 1}/{self.max_iterations}")
            message = await self.llm.chat_with_tools(
                messages=self.memory.to_litellm_messages(),
                tools=self.tools.get_schemas(),
            )

            # 没有 tool_calls，直接返回文本回复
            tool_calls = message.get("tool_calls")
            if not tool_calls:
                content = message.get("content") or ""
                self.memory.add_assistant(content)
                return AgentResult(text=content)

            # 先执行本轮所有 tool_call，遇到危险操作直接返回确认提示
            # 不提前把 assistant message 写入 memory，避免 tool message 缺失
            tool_results: list[tuple[str, str, str]] = []
            for tool_call in tool_calls:
                result = await self._handle_tool_call(user_id, tool_call)
                if result.requires_confirmation:
                    return result
                tool_results.append((tool_call["id"], tool_call["function"]["name"], result.text))

            # 所有 tool_call 都执行成功后，统一写入 memory
            self.memory.add_assistant(message.get("content", ""), tool_calls=tool_calls)
            for tool_call_id, tool_name, result_text in tool_results:
                self.memory.add_tool_result(tool_call_id, tool_name, result_text)

            # 如果这是最后一轮且还有 tool_calls，强制 LLM 总结回复
            if iteration == self.max_iterations - 1:
                final_message = await self.llm.chat_with_tools(
                    messages=self.memory.to_litellm_messages(),
                    tools=self.tools.get_schemas(),
                    tool_choice="none",
                )
                final_content = final_message.get("content") or self.catalog.get("agent.multi_step_summary")
                self.memory.add_assistant(final_content)
                return AgentResult(text=final_content)

        # 达到最大迭代次数
        return AgentResult(text=self.catalog.get("agent.iteration_exceeded"))

    async def _handle_confirmation(
        self, user_id: str, user_input: str, approval: Any
    ) -> AgentResult:
        """处理用户对 pending 操作的回复"""
        if self.confirmation.is_approval(user_input):
            approval = self.confirmation.approve(user_id)
            if approval is None:
                return AgentResult(text=self.catalog.get("agent.operation_expired"))
            tool = self.tools.get(approval.tool_name)
            result = await tool.execute(user_id=user_id, **approval.arguments)
            # 把执行结果加入记忆，保持对话上下文
            self.memory.add_assistant(
                self.catalog.get("agent.operation_executed", tool_name=approval.tool_name, result=result)
            )
            return AgentResult(text=result)

        if self.confirmation.is_denial(user_input):
            self.confirmation.deny(user_id)
            self.memory.add_assistant(self.catalog.get("agent.user_cancelled"))
            return AgentResult(text=self.catalog.get("agent.operation_cancelled"))

        # 用户回复既不是确认也不是拒绝，继续询问
        return AgentResult(
            text=self.catalog.get(
                "agent.confirmation_required",
                description=approval.description,
            )
        )

    async def _handle_tool_call(
        self, user_id: str, tool_call: dict[str, Any]
    ) -> AgentResult:
        """执行单个 tool_call，危险操作会中断并请求确认"""
        function = tool_call["function"]
        tool_name = function["name"]
        arguments = json.loads(function["arguments"])
        tool_call_id = tool_call["id"]

        logger.info(f"Agent 调用工具: {tool_name}, 参数: {arguments}")
        tool = self.tools.get(tool_name)

        # 危险操作：保存 pending 并中断
        if tool.is_dangerous:
            description = self._build_confirmation_desc(tool_name, arguments)
            self.confirmation.request(
                user_id=user_id,
                tool_name=tool_name,
                arguments=arguments,
                description=description,
            )
            return AgentResult(
                text=self.catalog.get(
                    "agent.confirmation_required",
                    description=description,
                ),
                requires_confirmation=True,
                pending_tool=tool_name,
            )

        # 普通工具：直接执行
        try:
            result = await tool.execute(user_id=user_id, **arguments)
        except Exception as exc:
            logger.exception(f"工具 {tool_name} 执行失败")
            result = self.catalog.get("agent.tool_execution_failed", exc=exc)

        return AgentResult(text=result)

    @staticmethod
    def _build_confirmation_desc(tool_name: str, arguments: dict) -> str:
        """构建给用户看的确认描述"""
        args_text = ", ".join(f"{k}={v}" for k, v in arguments.items())
        return f"{tool_name}({args_text})"
