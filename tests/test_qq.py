"""测试 QQ 适配器

验证：
- QQAdapter 可实例化并继承 PlatformAdapter
- C2C 私聊消息正确解析为 IncomingMessage
- 群 @ 消息正确解析为 IncomingMessage
- send 方法根据 chat_type 路由到正确 API
- 发送失败时重试
"""

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.adapters.base import PlatformAdapter
from src.adapters.qq import QQAdapter
from src.models.message import IncomingMessage, OutgoingMessage


@pytest.fixture
def adapter(tmp_path):
    """提供已初始化的 QQAdapter 实例"""
    inst = QQAdapter(
        app_id="test_app_id",
        app_secret="test_app_secret",
        workspace=str(tmp_path),
    )
    # 测试中需要操作 client API，手动挂载 mock client
    inst._client = MagicMock()
    return inst


def _make_c2c_message(
    user_openid="user_1",
    content="hello",
    message_id="msg_123",
    attachments=None,
):
    """构造模拟的 C2C 消息对象"""
    message = MagicMock()
    author = MagicMock()
    author.user_openid = user_openid
    message.author = author
    message.id = message_id
    message.content = content
    message.attachments = attachments or []
    return message


def _make_group_message(
    member_openid="member_1",
    group_openid="group_123",
    content="hello group",
    message_id="msg_456",
    attachments=None,
):
    """构造模拟的群 @ 消息对象"""
    message = MagicMock()
    author = MagicMock()
    author.member_openid = member_openid
    message.author = author
    message.group_openid = group_openid
    message.id = message_id
    message.content = content
    message.attachments = attachments or []
    return message


def test_instantiate(adapter):
    """QQAdapter 可以正常实例化并继承 PlatformAdapter"""
    assert isinstance(adapter, PlatformAdapter)
    assert adapter.app_id == "test_app_id"
    assert adapter.app_secret == "test_app_secret"
    assert adapter.workspace.exists()


@pytest.mark.asyncio
async def test_on_c2c_message_parses_p2p_message(adapter):
    """C2C 私聊消息应正确解析并调用 handler"""
    handler_mock = AsyncMock()
    adapter.handler = handler_mock
    message = _make_c2c_message(user_openid="user_1", content="run tests", message_id="msg_456")
    await adapter._on_c2c_message(message)

    handler_mock.assert_called_once()
    incoming = handler_mock.call_args[0][0]
    assert isinstance(incoming, IncomingMessage)
    assert incoming.user_id == "user_1"
    assert incoming.text == "run tests"
    assert incoming.message_id == "msg_456"
    assert incoming.chat_type == "c2c"
    assert incoming.chat_id == "user_1"


@pytest.mark.asyncio
async def test_on_group_at_message_parses_message(adapter):
    """群 @ 消息应正确解析并调用 handler"""
    handler_mock = AsyncMock()
    adapter.handler = handler_mock
    message = _make_group_message(
        member_openid="member_1",
        group_openid="group_123",
        content="run tests in group",
        message_id="msg_789",
    )
    await adapter._on_group_at_message(message)

    handler_mock.assert_called_once()
    incoming = handler_mock.call_args[0][0]
    assert isinstance(incoming, IncomingMessage)
    assert incoming.user_id == "member_1"
    assert incoming.text == "run tests in group"
    assert incoming.message_id == "msg_789"
    assert incoming.chat_type == "group"
    assert incoming.chat_id == "group_123"


@pytest.mark.asyncio
async def test_send_routes_to_c2c(adapter):
    """chat_type=c2c 时应调用 post_c2c_message"""
    msg = OutgoingMessage(
        user_id="user_1",
        text="reply text",
        chat_type="c2c",
        chat_id="user_1",
    )
    adapter._client.api.post_c2c_message = AsyncMock()
    adapter._client.api.post_group_message = AsyncMock()

    await adapter.send(msg)

    adapter._client.api.post_c2c_message.assert_called_once()
    adapter._client.api.post_group_message.assert_not_called()
    call_kwargs = adapter._client.api.post_c2c_message.call_args.kwargs
    assert call_kwargs["openid"] == "user_1"
    assert call_kwargs["msg_type"] == 0
    assert call_kwargs["content"] == "reply text"


@pytest.mark.asyncio
async def test_send_routes_to_group(adapter):
    """chat_type=group 时应调用 post_group_message"""
    msg = OutgoingMessage(
        user_id="member_1",
        text="group reply",
        chat_type="group",
        chat_id="group_123",
    )
    adapter._client.api.post_c2c_message = AsyncMock()
    adapter._client.api.post_group_message = AsyncMock()

    await adapter.send(msg)

    adapter._client.api.post_group_message.assert_called_once()
    adapter._client.api.post_c2c_message.assert_not_called()
    call_kwargs = adapter._client.api.post_group_message.call_args.kwargs
    assert call_kwargs["group_openid"] == "group_123"
    assert call_kwargs["msg_type"] == 0
    assert call_kwargs["content"] == "group reply"


@pytest.mark.asyncio
async def test_send_retry_and_failure(adapter):
    """发送失败时应重试 3 次后返回 False"""
    msg = OutgoingMessage(user_id="user_1", text="retry test")
    adapter._client.api.post_c2c_message = AsyncMock(side_effect=Exception("API error"))
    adapter._client.api.post_group_message = AsyncMock()

    with patch("asyncio.sleep", new=AsyncMock()):
        result = await adapter.send(msg)

    assert result is False
    assert adapter._client.api.post_c2c_message.call_count == 3
    adapter._client.api.post_group_message.assert_not_called()


@pytest.mark.asyncio
async def test_download_attachment_saves_media(adapter, tmp_path):
    """附件应被下载并填充 image_paths"""
    handler_mock = AsyncMock()
    adapter.handler = handler_mock

    attachment = MagicMock()
    attachment.url = "http://example.com/image.png"
    attachment.filename = "test.png"
    attachment.content_type = "image/png"
    attachment.id = "att_abc"

    with patch("httpx.get") as mock_get:
        mock_response = MagicMock()
        mock_response.raise_for_status.return_value = None
        mock_response.content = b"fake-image-data"
        mock_get.return_value = mock_response

        message = _make_c2c_message(
            user_openid="user_1",
            content="with image",
            attachments=[attachment],
        )
        await adapter._on_c2c_message(message)

    handler_mock.assert_called_once()
    incoming = handler_mock.call_args[0][0]
    assert len(incoming.image_paths) == 1
    assert Path(incoming.image_paths[0]).exists()
    assert incoming.image_paths[0].endswith("test_att_abc.png")


@pytest.mark.asyncio
async def test_stop_closes_client(adapter):
    """stop 应调用 client.close"""
    adapter._client.close = AsyncMock()
    await adapter.stop()
    adapter._client.close.assert_called_once()


@pytest.mark.asyncio
async def test_send_not_started(adapter):
    """适配器未启动时 send 应返回 False"""
    adapter._client = None
    msg = OutgoingMessage(user_id="user_1", text="test")
    result = await adapter.send(msg)
    assert result is False
