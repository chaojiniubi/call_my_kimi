"""LLM 客户端封装

基于 LiteLLM 提供统一的 LLM 调用接口。
"""

import litellm

from src.config import LLMConfig


class LLMClient:
    """LLM 客户端"""

    def __init__(self, cfg: LLMConfig):
        self.cfg = cfg

    def ask(self, prompt: str) -> str:
        """发送单轮用户消息并返回模型回复内容"""
        resp = litellm.completion(
            model=f"{self.cfg.provider}/{self.cfg.model}",
            messages=[{"role": "user", "content": prompt}],
            api_key=self.cfg.api_key,
            base_url=self.cfg.base_url or None,
        )
        return resp["choices"][0]["message"]["content"]
