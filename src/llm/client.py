"""LLM 客户端封装

基于 LiteLLM 提供统一的 LLM 调用接口。
"""

import asyncio
from typing import Any

import litellm

from src.config import LLMConfig


class LLMClient:
    """LLM 客户端"""

    def __init__(self, cfg: LLMConfig):
        self.cfg = cfg

    def _build_model(self) -> str:
        """构造 litellm 识别的 model 名称"""
        return f"{self.cfg.provider}/{self.cfg.model}"

    def _base_kwargs(self) -> dict[str, Any]:
        """构造通用调用参数"""
        return {
            "api_key": self.cfg.api_key,
            "base_url": self.cfg.base_url or None,
            "timeout": 10,
        }

    def _ask_sync(self, prompt: str) -> str:
        """同步：发送单轮用户消息并返回模型回复内容"""
        resp = litellm.completion(
            model=self._build_model(),
            messages=[{"role": "user", "content": prompt}],
            **self._base_kwargs(),
        )
        return resp["choices"][0]["message"]["content"]

    def _chat_sync(self, messages: list[dict[str, Any]]) -> dict[str, Any]:
        """同步：多轮对话调用，返回完整 message 对象"""
        resp = litellm.completion(
            model=self._build_model(),
            messages=messages,
            **self._base_kwargs(),
        )
        return resp["choices"][0]["message"]

    def _chat_with_tools_sync(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        tool_choice: str | dict[str, Any] = "auto",
    ) -> dict[str, Any]:
        """同步：带工具调用的多轮对话，返回完整 message 对象"""
        resp = litellm.completion(
            model=self._build_model(),
            messages=messages,
            tools=tools,
            tool_choice=tool_choice,
            **self._base_kwargs(),
        )
        return resp["choices"][0]["message"]

    async def ask(self, prompt: str) -> str:
        """异步：发送单轮用户消息并返回模型回复内容"""
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, self._ask_sync, prompt)

    async def chat(self, messages: list[dict[str, Any]]) -> dict[str, Any]:
        """异步：多轮对话调用，返回完整 message 对象"""
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, self._chat_sync, messages)

    async def chat_with_tools(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        tool_choice: str | dict[str, Any] = "auto",
    ) -> dict[str, Any]:
        """异步：带工具调用的多轮对话，返回完整 message 对象"""
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, self._chat_with_tools_sync, messages, tools, tool_choice)
