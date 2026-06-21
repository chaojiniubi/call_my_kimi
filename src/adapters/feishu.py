"""飞书适配器模块

基于飞书开放平台 WebSocket 的机器人适配器实现，支持：
- 接收用户私聊消息（需白名单校验）
- 向用户发送文本回复

依赖：lark-oapi SDK
"""

import asyncio
import json
import time

from lark_oapi import Client
from lark_oapi.api.im.v1 import (
    CreateMessageRequest,
    CreateMessageRequestBody,
    P2ImMessageReceiveV1,
)
from lark_oapi.ws.client import Client as WebsocketClient
from loguru import logger

from src.adapters.base import PlatformAdapter
from src.models.message import IncomingMessage, OutgoingMessage


class FeishuAdapter(PlatformAdapter):
    """飞书平台适配器

    职责：
    - 通过飞书 WebSocket 接收用户私聊消息
    - 校验发送者是否在白名单中
    - 通过飞书 API 发送文本回复
    """

    MAX_RETRIES = 3
    RETRY_DELAY = 1.0

    def __init__(self, app_id: str, app_secret: str, whitelist: list[str]):
        """初始化飞书适配器

        Args:
            app_id: 飞书自建应用 App ID
            app_secret: 飞书自建应用 App Secret
            whitelist: 允许交互的用户 open_id 列表
        """
        self.app_id = app_id
        self.app_secret = app_secret
        self.whitelist = set(whitelist)
        self.handler = None
        self._client = Client.builder().app_id(self.app_id).app_secret(self.app_secret).build()

    async def start(self, handler: callable) -> None:
        """启动 WebSocket 客户端并监听消息

        Args:
            handler: 消息处理回调，接收 IncomingMessage。
        """
        self.handler = handler
        client = WebsocketClient(self.app_id, self.app_secret, event_handler=self._on_event)
        client.start()

    def _on_event(self, event: P2ImMessageReceiveV1) -> None:
        """处理飞书消息事件

        仅处理私聊（p2p）消息，且发送者需在白名单中。
        解析消息后调用 handler 将 IncomingMessage 传递给上层。

        Args:
            event: 飞书事件对象，预期为 P2ImMessageReceiveV1 类型。
        """
        msg = event.event.message
        if msg.chat_type != "p2p":
            return
        sender = msg.sender.sender_id.open_id
        if sender not in self.whitelist:
            return
        content = json.loads(msg.content)
        incoming = IncomingMessage(
            user_id=sender,
            text=content.get("text", ""),
            message_id=msg.message_id,
        )
        if self.handler:
            asyncio.create_task(self.handler(incoming))

    async def send(self, msg: OutgoingMessage) -> bool:
        """通过飞书 API 发送文本消息

        Args:
            msg: 待发送的回复消息，包含 user_id 和 text。

        Returns:
            bool: 发送成功返回 True，失败返回 False。
        """
        request = (
            CreateMessageRequest.builder()
            .receive_id_type("open_id")
            .request_body(
                CreateMessageRequestBody.builder()
                .receive_id(msg.user_id)
                .msg_type("text")
                .content(json.dumps({"text": msg.text}, ensure_ascii=False))
                .build()
            )
            .build()
        )
        for attempt in range(1, self.MAX_RETRIES + 1):
            try:
                self._client.im.v1.message.create(request)
                return True
            except Exception as e:
                logger.error(f"飞书消息发送失败 (尝试 {attempt}/{self.MAX_RETRIES}): {e}")
                if attempt < self.MAX_RETRIES:
                    time.sleep(self.RETRY_DELAY)
        return False
