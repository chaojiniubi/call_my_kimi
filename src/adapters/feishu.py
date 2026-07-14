"""飞书适配器模块

基于飞书开放平台 WebSocket 的机器人适配器实现，支持：
- 接收用户私聊消息（文本、图片、视频、文件，需白名单校验）
- 向用户发送文本回复

依赖：lark-oapi SDK
"""

import asyncio
import json
import shutil
import time
from pathlib import Path

import lark_oapi as lark
from lark_oapi import Client
from lark_oapi.api.im.v1 import (
    CreateMessageRequest,
    CreateMessageRequestBody,
    GetMessageResourceRequest,
    GetMessageResourceRequestBuilder,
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
    - 下载图片/视频等媒体资源到 workspace/temp_file/<user_id>/
    - 通过飞书 API 发送文本回复
    """

    MAX_RETRIES = 3
    RETRY_DELAY = 1.0
    VIDEO_EXTENSIONS = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".flv", ".wmv"}

    def __init__(
        self,
        app_id: str,
        app_secret: str,
        whitelist: list[str],
        workspace: str,
        encrypt_key: str = "",
    ):
        """初始化飞书适配器

        Args:
            app_id: 飞书自建应用 App ID
            app_secret: 飞书自建应用 App Secret
            whitelist: 允许交互的用户 open_id 列表
            workspace: 工作区根目录，用于存放下载的临时媒体文件
            encrypt_key: 飞书事件加密密钥，为空时不校验事件签名
        """
        self.app_id = app_id
        self.app_secret = app_secret
        self.encrypt_key = encrypt_key
        self.whitelist = set(whitelist)
        self.workspace = Path(workspace)
        self.handler = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._client = Client.builder().app_id(self.app_id).app_secret(self.app_secret).build()
        self._ws_client: WebsocketClient | None = None

    async def start(self, handler: callable) -> None:
        """启动 WebSocket 客户端并监听消息

        Args:
            handler: 消息处理回调，接收 IncomingMessage。
        """
        self.handler = handler
        self._loop = asyncio.get_running_loop()
        event_handler = (
            lark.EventDispatcherHandler.builder(self.encrypt_key, "")
            .register_p2_im_message_receive_v1(self._on_event)
            .build()
        )
        self._ws_client = WebsocketClient(self.app_id, self.app_secret, event_handler=event_handler)
        # Lark 的 WebSocket 客户端内部自行管理事件循环，需在独立线程中启动，
        # 避免与主 asyncio 事件循环冲突。
        await asyncio.to_thread(self._ws_client.start)

    def _user_temp_dir(self, user_id: str) -> Path:
        """返回该用户的临时媒体目录"""
        return self.workspace / "temp_file" / user_id

    def _ensure_user_temp_dir(self, user_id: str) -> Path:
        """确保该用户的临时媒体目录存在"""
        temp_dir = self._user_temp_dir(user_id)
        temp_dir.mkdir(parents=True, exist_ok=True)
        return temp_dir

    @staticmethod
    def _is_video(file_name: str | None) -> bool:
        """根据扩展名判断是否为视频文件"""
        if not file_name:
            return False
        return Path(file_name).suffix.lower() in FeishuAdapter.VIDEO_EXTENSIONS

    def _parse_post_content(
        self,
        content: dict,
        sender: str,
        message_id: str,
    ) -> tuple[str, list[str]]:
        """解析飞书 post（富文本）消息内容

        post 消息格式：
        {
            "zh_cn": {
                "title": "",
                "content": [
                    [{"tag": "text", "text": "..."}],
                    [{"tag": "img", "image_key": "..."}],
                    ...
                ]
            }
        }

        Returns:
            (text, image_paths) 元组
        """
        text_parts: list[str] = []
        image_paths: list[str] = []

        post_data = content.get("zh_cn") or content.get("en_us") or content
        if not isinstance(post_data, dict):
            return "", []

        # 提取标题
        title = post_data.get("title", "")
        if title:
            text_parts.append(title)

        # 解析 content 数组
        content_blocks = post_data.get("content", [])
        if not isinstance(content_blocks, list):
            return "\n".join(text_parts), image_paths

        for block in content_blocks:
            if not isinstance(block, list):
                continue
            for element in block:
                if not isinstance(element, dict):
                    continue
                tag = element.get("tag", "")
                if tag == "text":
                    text_parts.append(element.get("text", ""))
                elif tag == "img":
                    image_key = element.get("image_key", "")
                    if image_key:
                        local_path = self._download_media(sender, message_id, image_key, "image")
                        if local_path:
                            image_paths.append(str(local_path))
                # 其他 tag（a、at 等）暂时忽略文字内容

        return "\n".join(text_parts), image_paths

    @staticmethod
    def _sanitize_file_name(name: str) -> str:
        """清理文件名中不适合文件系统的字符"""
        # 保留常见字符，移除路径分隔符和空白
        keep_chars = (" ", ".", "_", "-")
        sanitized = "".join(c for c in name if c.isalnum() or c in keep_chars)
        return sanitized.strip() or "media"

    def _download_media(
        self,
        user_id: str,
        message_id: str,
        file_key: str,
        resource_type: str,
        file_name: str | None = None,
    ) -> Path | None:
        """下载飞书媒体资源并保存到临时目录

        Args:
            user_id: 用户 open_id
            message_id: 飞书消息 ID
            file_key: 资源 key（image_key / file_key）
            resource_type: 资源类型，"image" 或 "file"
            file_name: 文件原始名称，用于推断扩展名

        Returns:
            保存后的本地路径，失败返回 None
        """
        if not file_key:
            return None

        request = (
            GetMessageResourceRequestBuilder()
            .message_id(message_id)
            .file_key(file_key)
            .type(resource_type)
            .build()
        )
        try:
            response = self._client.im.v1.message_resource.get(request)
        except Exception as exc:
            logger.error("下载飞书媒体资源失败: {}", exc)
            return None

        if not response.success():
            logger.error(
                "下载飞书媒体资源失败: message_id={}, file_key={}, code={}",
                message_id,
                file_key,
                getattr(response, "code", "unknown"),
            )
            return None

        temp_dir = self._ensure_user_temp_dir(user_id)

        # 确定扩展名
        if file_name:
            suffix = Path(file_name).suffix.lower()
            base = self._sanitize_file_name(Path(file_name).stem)
        else:
            suffix = ".png" if resource_type == "image" else ""
            base = "media"

        # 用 message_id + file_key 保证唯一，避免文件名冲突
        safe_key = file_key.replace("/", "_").replace(":", "_")
        local_name = f"{base}_{safe_key}{suffix}"
        local_path = temp_dir / local_name

        try:
            with open(local_path, "wb") as f:
                shutil.copyfileobj(response.file, f)
            logger.info("媒体资源已保存: {}", local_path)
            return local_path
        except Exception as exc:
            logger.error("保存媒体资源失败: {}", exc)
            return None
        finally:
            try:
                response.file.close()
            except Exception:
                pass

    def _on_event(self, event: P2ImMessageReceiveV1) -> None:
        """处理飞书消息事件

        仅处理私聊（p2p）消息，且发送者需在白名单中。
        解析消息后通过主事件循环调度 handler。
        """
        msg = event.event.message
        sender = event.event.sender.sender_id.open_id

        # 过滤非消息类型的事件（如已读回执、用户进入会话等）
        if not hasattr(msg, "message_type"):
            logger.debug(f"收到非消息事件，忽略: sender={sender}")
            return

        logger.info(f"收到飞书消息: chat_type={msg.chat_type}, sender={sender}, type={msg.message_type}")
        if msg.chat_type != "p2p":
            return
        if sender not in self.whitelist:
            logger.warning(f"发送者 {sender} 不在白名单中，忽略消息")
            return

        text = ""
        image_paths: list[str] = []
        video_paths: list[str] = []

        try:
            content = json.loads(msg.content)
        except json.JSONDecodeError:
            content = {}

        if msg.message_type == "text":
            text = content.get("text", "")
        elif msg.message_type == "post":
            # 飞书富文本消息：可能包含文字+图片混合
            text, image_paths = self._parse_post_content(content, sender, msg.message_id)
        elif msg.message_type == "image":
            image_key = content.get("image_key", "")
            local_path = self._download_media(sender, msg.message_id, image_key, "image")
            if local_path:
                image_paths.append(str(local_path))
        elif msg.message_type == "media":
            # 飞书 video 消息类型为 media
            file_key = content.get("file_key", "")
            local_path = self._download_media(sender, msg.message_id, file_key, "file")
            if local_path:
                video_paths.append(str(local_path))
        elif msg.message_type == "file":
            file_key = content.get("file_key", "")
            file_name = content.get("file_name", "")
            local_path = self._download_media(sender, msg.message_id, file_key, "file", file_name)
            if local_path:
                if self._is_video(file_name):
                    video_paths.append(str(local_path))
                else:
                    # 非视频文件暂时按图片路径传递，由 Kimi 自行判断是否可读
                    image_paths.append(str(local_path))
        else:
            logger.warning(f"暂不支持的飞书消息类型: {msg.message_type}")
            return

        incoming = IncomingMessage(
            user_id=sender,
            text=text,
            message_id=msg.message_id,
            image_paths=image_paths,
            video_paths=video_paths,
        )
        if self.handler:
            if self._loop is None:
                task = asyncio.create_task(self.handler(incoming))
                task.add_done_callback(self._on_handler_done)
            else:
                self._loop.call_soon_threadsafe(self._schedule_handler, incoming)

    def _schedule_handler(self, incoming: IncomingMessage) -> None:
        """在主事件循环线程中调度 handler 协程"""
        task = asyncio.create_task(self.handler(incoming))
        task.add_done_callback(self._on_handler_done)

    def _on_handler_done(self, task: asyncio.Task) -> None:
        """记录 handler 执行过程中的未捕获异常"""
        exc = task.exception()
        if exc is not None:
            logger.exception(f"消息处理异常: {exc}")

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

    async def stop(self) -> None:
        """停止 WebSocket 客户端

        如果当前飞书 SDK 支持主动停止，则调用 stop()；否则仅记录警告，
        等待连接超时或进程退出。
        """
        if self._ws_client is None:
            return
        try:
            if hasattr(self._ws_client, "stop"):
                # 部分 Lark SDK 版本提供 stop 方法
                await asyncio.to_thread(self._ws_client.stop)
                logger.info("飞书 WebSocket 客户端已停止")
            else:
                logger.warning(
                    "当前飞书 SDK 版本不支持主动停止 WebSocket，"
                    "关闭时可能需要等待连接超时或进程退出"
                )
        except Exception as exc:
            logger.warning("停止飞书 WebSocket 客户端失败：{}", exc)
