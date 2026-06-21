"""测试飞书适配器

验证：
- FeishuAdapter 可实例化并继承 PlatformAdapter
- 白名单过滤逻辑（非白名单用户消息被忽略）
- 群聊消息被忽略
- 私聊消息正确解析为 IncomingMessage
- send 方法正确构造飞书 API 请求
"""

import asyncio
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.adapters.feishu import FeishuAdapter
from src.models.message import IncomingMessage, OutgoingMessage


@pytest.fixture
def adapter():
    """提供已初始化的 FeishuAdapter 实例"""
    return FeishuAdapter(
        app_id="test_app_id",
        app_secret="test_app_secret",
        whitelist=["user_1", "user_2"],
    )


def test_instantiate(adapter):
    """FeishuAdapter 可以正常实例化并继承 PlatformAdapter"""
    from src.adapters.base import PlatformAdapter

    assert isinstance(adapter, PlatformAdapter)
    assert adapter.app_id == "test_app_id"
    assert adapter.app_secret == "test_app_secret"
    assert adapter.whitelist == {"user_1", "user_2"}


def _make_event(chat_type="p2p", sender_id="user_1", content_text="hello", message_id="msg_123"):
    """构造模拟的飞书事件对象"""
    event = MagicMock()
    event.event.message.chat_type = chat_type
    event.event.message.sender.sender_id.open_id = sender_id
    event.event.message.content = json.dumps({"text": content_text})
    event.event.message.message_id = message_id
    return event


def test_on_event_ignores_group_message(adapter):
    """群聊消息应被忽略，handler 不被调用"""
    handler_mock = MagicMock()
    adapter.handler = handler_mock
    event = _make_event(chat_type="group")
    adapter._on_event(event)
    handler_mock.assert_not_called()


def test_on_event_ignores_non_whitelist_user(adapter):
    """非白名单用户消息应被忽略，handler 不被调用"""
    handler_mock = MagicMock()
    adapter.handler = handler_mock
    event = _make_event(sender_id="unknown_user")
    adapter._on_event(event)
    handler_mock.assert_not_called()


@pytest.mark.asyncio
async def test_on_event_parses_p2p_message(adapter):
    """白名单用户的私聊消息应正确解析并调用 handler"""
    handler_mock = AsyncMock()
    adapter.handler = handler_mock
    event = _make_event(sender_id="user_1", content_text="run tests", message_id="msg_456")
    adapter._on_event(event)
    # 给事件循环一个机会执行 create_task 创建的任务
    await asyncio.sleep(0)
    handler_mock.assert_called_once()
    incoming = handler_mock.call_args[0][0]
    assert isinstance(incoming, IncomingMessage)
    assert incoming.user_id == "user_1"
    assert incoming.text == "run tests"
    assert incoming.message_id == "msg_456"


@pytest.mark.asyncio
async def test_on_event_empty_text(adapter):
    """消息内容中无 text 字段时，text 默认为空字符串"""
    handler_mock = AsyncMock()
    adapter.handler = handler_mock
    event = _make_event(sender_id="user_2")
    event.event.message.content = json.dumps({})
    adapter._on_event(event)
    # 给事件循环一个机会执行 create_task 创建的任务
    await asyncio.sleep(0)
    incoming = handler_mock.call_args[0][0]
    assert incoming.text == ""


@pytest.mark.asyncio
async def test_send_constructs_request(adapter):
    """send 方法应正确构造飞书 API 请求并调用创建消息接口"""
    msg = OutgoingMessage(user_id="user_1", text="reply text")

    with patch("src.adapters.feishu.Client") as MockClient:
        mock_builder = MagicMock()
        mock_client = MagicMock()
        MockClient.builder.return_value = mock_builder
        mock_builder.app_id.return_value = mock_builder
        mock_builder.app_secret.return_value = mock_builder
        mock_builder.build.return_value = mock_client

        await adapter.send(msg)

        MockClient.builder.assert_called_once()
        mock_builder.app_id.assert_called_once_with("test_app_id")
        mock_builder.app_secret.assert_called_once_with("test_app_secret")
        mock_client.im.v1.message.create.assert_called_once()
        call_args = mock_client.im.v1.message.create.call_args[0][0]
        assert call_args.receive_id_type == "open_id"
        assert call_args.request_body.receive_id == "user_1"
        assert call_args.request_body.msg_type == "text"
        assert json.loads(call_args.request_body.content) == {"text": "reply text"}
