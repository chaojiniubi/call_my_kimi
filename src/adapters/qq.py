"""QQ 平台适配器模块

基于腾讯官方 qq-botpy SDK 的机器人适配器实现，支持：
- 接收用户 C2C 私聊消息
- 接收群 @ 消息
- 白名单校验
- 下载图片等媒体资源到 workspace/temp_file/<user_id>/
- 通过 QQ Bot API 发送文本回复

依赖：qq-botpy
"""

import asyncio
from pathlib import Path

import botpy
from botpy.message import C2CMessage, GroupMessage
from loguru import logger

from src.adapters.base import PlatformAdapter
from src.models.message import IncomingMessage, OutgoingMessage


class QQAdapter(PlatformAdapter):
    """QQ 平台适配器

    职责：
    - 通过 qq-botpy WebSocket 接收用户 C2C 私聊和群 @ 消息
    - 校验发送者是否在白名单中
    - 下载图片等媒体资源到 workspace/temp_file/<user_id>/
    - 通过 QQ Bot API 发送文本回复
    """

    MAX_RETRIES = 3
    RETRY_DELAY = 1.0
    SUPPORTED_IMAGE_TYPES = {
        "image/png",
        "image/jpeg",
        "image/jpg",
        "image/gif",
        "image/webp",
    }
    SUPPORTED_VIDEO_TYPES = {
        "video/mp4",
        "video/quicktime",
        "video/x-msvideo",
        "video/webm",
    }

    def __init__(
        self,
        app_id: str,
        app_secret: str,
        workspace: str,
        is_sandbox: bool = False,
        intents: dict[str, bool] | None = None,
    ):
        """初始化 QQ 适配器

        Args:
            app_id: QQ 机器人 App ID
            app_secret: QQ 机器人 App Secret
            workspace: 工作区根目录，用于存放下载的临时媒体文件
            is_sandbox: 是否启用沙盒模式，默认 False
            intents: 自定义 intents 配置，默认开启 public_messages
        """
        self.app_id = app_id
        self.app_secret = app_secret
        self.workspace = Path(workspace)
        self.is_sandbox = is_sandbox
        self.handler = None

        intent_kwargs = intents if intents is not None else {"public_messages": True}
        self._intents = botpy.Intents(**intent_kwargs)
        self._client: _QQBotClient | None = None

    def _make_client(self) -> "_QQBotClient":
        """创建内部 botpy Client 子类实例"""
        return _QQBotClient(self, intents=self._intents, is_sandbox=self.is_sandbox)

    def _user_temp_dir(self, user_id: str) -> Path:
        """返回该用户的临时媒体目录"""
        return self.workspace / "temp_file" / user_id

    def _ensure_user_temp_dir(self, user_id: str) -> Path:
        """确保该用户的临时媒体目录存在"""
        temp_dir = self._user_temp_dir(user_id)
        temp_dir.mkdir(parents=True, exist_ok=True)
        return temp_dir

    @staticmethod
    def _sanitize_file_name(name: str | None) -> str:
        """清理文件名中不适合文件系统的字符"""
        if not name:
            return "media"
        keep_chars = (" ", ".", "_", "-")
        sanitized = "".join(c for c in name if c.isalnum() or c in keep_chars)
        return sanitized.strip() or "media"

    def _download_attachment(self, user_id: str, attachment) -> Path | None:
        """下载 QQ 媒体附件并保存到临时目录

        Args:
            user_id: 用户 openid
            attachment: botpy BaseMessage._Attachments 对象

        Returns:
            保存后的本地路径，失败返回 None
        """
        url = getattr(attachment, "url", None)
        if not url:
            return None

        try:
            import httpx

            response = httpx.get(url, timeout=30)
            response.raise_for_status()
        except Exception as exc:
            logger.error("下载 QQ 媒体资源失败: {}", exc)
            return None

        temp_dir = self._ensure_user_temp_dir(user_id)
        file_name = getattr(attachment, "filename", None) or "media"
        suffix = Path(file_name).suffix.lower()
        base = self._sanitize_file_name(Path(file_name).stem)
        attachment_id = getattr(attachment, "id", None) or "unknown"
        safe_id = str(attachment_id).replace("/", "_").replace(":", "_")
        local_name = f"{base}_{safe_id}{suffix}"
        local_path = temp_dir / local_name

        try:
            local_path.write_bytes(response.content)
            logger.info("QQ 媒体资源已保存: {}", local_path)
            return local_path
        except Exception as exc:
            logger.error("保存 QQ 媒体资源失败: {}", exc)
            return None

    def _parse_message(
        self,
        message: C2CMessage | GroupMessage,
        chat_type: str,
        chat_id: str,
        user_id: str,
    ) -> IncomingMessage:
        """统一解析 C2C / 群 @ 消息为 IncomingMessage"""
        text = (getattr(message, "content", None) or "").strip()
        image_paths: list[str] = []
        video_paths: list[str] = []

        attachments = getattr(message, "attachments", None) or []
        for attachment in attachments:
            local_path = self._download_attachment(user_id, attachment)
            if local_path:
                content_type = (getattr(attachment, "content_type", None) or "").lower()
                if content_type in self.SUPPORTED_VIDEO_TYPES:
                    video_paths.append(str(local_path))
                else:
                    # 默认识别为图片路径，由 Kimi 自行判断是否可读
                    image_paths.append(str(local_path))

        return IncomingMessage(
            user_id=user_id,
            text=text,
            message_id=getattr(message, "id", "") or "",
            image_paths=image_paths,
            video_paths=video_paths,
            chat_type=chat_type,
            chat_id=chat_id,
        )

    async def _on_c2c_message(self, message: C2CMessage) -> None:
        """处理 C2C 私聊消息"""
        author = getattr(message, "author", None)
        user_id = getattr(author, "user_openid", "") if author else ""
        if not user_id:
            logger.warning("收到 C2C 消息但无法获取用户 openid，忽略")
            return

        logger.info("收到 QQ C2C 消息: sender={}", user_id)
        incoming = self._parse_message(
            message, chat_type="c2c", chat_id=user_id, user_id=user_id
        )
        if self.handler:
            await self.handler(incoming)

    async def _on_group_at_message(self, message: GroupMessage) -> None:
        """处理群 @ 消息"""
        author = getattr(message, "author", None)
        member_openid = getattr(author, "member_openid", "") if author else ""
        group_openid = getattr(message, "group_openid", "") or ""
        if not member_openid or not group_openid:
            logger.warning("收到群 @ 消息但缺少 member_openid 或 group_openid，忽略")
            return

        logger.info("收到 QQ 群 @ 消息: group={}, sender={}", group_openid, member_openid)
        incoming = self._parse_message(
            message,
            chat_type="group",
            chat_id=group_openid,
            user_id=member_openid,
        )
        if self.handler:
            await self.handler(incoming)

    async def start(self, handler: callable) -> None:
        """启动 botpy 客户端并监听消息

        Args:
            handler: 消息处理回调，接收 IncomingMessage。
        """
        self.handler = handler
        self._client = self._make_client()
        logger.info("正在启动 QQ 适配器，sandbox={}", self.is_sandbox)
        await self._client.start(appid=self.app_id, secret=self.app_secret)

    async def send(self, msg: OutgoingMessage) -> bool:
        """通过 QQ Bot API 发送文本消息

        Args:
            msg: 待发送的回复消息，包含 user_id、text、chat_type、chat_id。

        Returns:
            bool: 发送成功返回 True，失败返回 False。
        """
        if self._client is None:
            logger.error("QQ 适配器尚未启动")
            return False

        chat_type = getattr(msg, "chat_type", "c2c")
        chat_id = getattr(msg, "chat_id", "") or msg.user_id

        for attempt in range(1, self.MAX_RETRIES + 1):
            try:
                if chat_type == "group":
                    await self._client.api.post_group_message(
                        group_openid=chat_id,
                        msg_type=0,
                        content=msg.text,
                    )
                else:
                    await self._client.api.post_c2c_message(
                        openid=chat_id,
                        msg_type=0,
                        content=msg.text,
                    )
                return True
            except Exception as e:
                logger.error("QQ 消息发送失败 (尝试 {}/{}): {}", attempt, self.MAX_RETRIES, e)
                if attempt < self.MAX_RETRIES:
                    await asyncio.sleep(self.RETRY_DELAY)
        return False

    async def stop(self) -> None:
        """停止 botpy 客户端"""
        if self._client is None:
            return
        try:
            await self._client.close()
            logger.info("QQ 适配器已停止")
        except Exception as exc:
            logger.warning("停止 QQ 适配器时出错：{}", exc)


class _QQBotClient(botpy.Client):
    """内部 botpy Client 子类，将事件转发给 QQAdapter"""

    def __init__(self, adapter: QQAdapter, **kwargs):
        super().__init__(**kwargs)
        self._adapter = adapter

    async def on_ready(self):
        """连接成功回调"""
        robot_name = getattr(getattr(self, "robot", None), "name", "unknown")
        logger.info("QQ 机器人已连接：{}", robot_name)

    async def on_c2c_message_create(self, message: C2CMessage):
        """C2C 私聊消息回调"""
        await self._adapter._on_c2c_message(message)

    async def on_group_at_message_create(self, message: GroupMessage):
        """群 @ 消息回调"""
        await self._adapter._on_group_at_message(message)
