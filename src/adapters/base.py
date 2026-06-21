"""平台适配器基类模块

定义平台适配器的抽象基类，所有具体平台适配器（如 CLI、WebSocket、IM 等）
必须继承自 PlatformAdapter 并实现其抽象方法。
"""

from abc import ABC, abstractmethod

from src.models.message import IncomingMessage, OutgoingMessage


class PlatformAdapter(ABC):
    """平台适配器抽象基类

    职责：
    - 提供统一的消息接收和发送接口
    - 屏蔽底层平台差异（CLI、WebSocket、IM Bot 等）

    子类必须实现：
    - start(handler): 启动适配器并注册消息处理回调
    - send(msg): 向指定用户发送消息
    """

    @abstractmethod
    async def start(self, handler: callable) -> None:
        """启动适配器

        Args:
            handler: 消息处理回调，接收 IncomingMessage，返回 None。
                     适配器在收到用户消息后调用此函数。
        """
        ...

    @abstractmethod
    async def send(self, msg: OutgoingMessage) -> None:
        """发送消息给用户

        Args:
            msg: 待发送的回复消息，包含 user_id 和 text。
        """
        ...
