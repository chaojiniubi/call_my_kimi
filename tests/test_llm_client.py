"""测试 LLM 客户端

验证：
- LLMClient.ask 能正确调用 litellm.completion 并返回内容
- base_url 为空字符串时传递 None
"""

import pytest

from src.llm.client import LLMClient


@pytest.fixture
def anyio_backend():
    return "asyncio"
from src.config import LLMConfig


@pytest.mark.anyio
async def test_ask(mocker):
    """ask 应调用 litellm.completion 并返回 choices[0].message.content"""
    cfg = LLMConfig(provider="openai", model="gpt-4o-mini", api_key="k", base_url="http://test")
    client = LLMClient(cfg)
    mocker.patch(
        "litellm.completion",
        return_value={"choices": [{"message": {"content": "simple"}}]},
    )
    result = await client.ask("hello")
    assert "simple" in result


@pytest.mark.anyio
async def test_ask_base_url_empty(mocker):
    """base_url 为空字符串时应传递 None"""
    cfg = LLMConfig(provider="openai", model="gpt-4o-mini", api_key="k", base_url="")
    client = LLMClient(cfg)
    mock = mocker.patch(
        "litellm.completion",
        return_value={"choices": [{"message": {"content": "ok"}}]},
    )
    await client.ask("hi")
    _, kwargs = mock.call_args
    assert kwargs.get("base_url") is None
