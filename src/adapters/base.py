"""平台适配器基类模块

定义平台适配器的抽象基类，所有具体平台适配器（如 CLI、WebSocket、IM 等）
必须继承自 PlatformAdapter 并实现其抽象方法。
"""

from abc import ABC, abstractmethod

from src.models.message import ExecutionResult, IncomingMessage, OutgoingMessage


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

    async def stop(self) -> None:
        """停止适配器（可选实现）

        子类可重写此方法以执行优雅关闭。默认空实现保证向后兼容。
        """
        ...


class CodeAssistantAdapter(ABC):
    """代码助手适配器抽象基类

    职责：
    - 提供统一的代码任务执行接口
    - 屏蔽底层代码助手差异（Kimi、Claude 等）

    子类必须实现：
    - execute(project_path, task, timeout): 在指定项目路径执行代码任务
    """

    @abstractmethod
    async def execute(
        self,
        project_path: str,
        task: str,
        timeout: int = 600,
        **kwargs,
    ) -> ExecutionResult:
        """执行代码任务

        Args:
            project_path: 项目根目录路径
            task: 任务描述字符串
            timeout: 超时时间（秒），默认 600
            **kwargs: 各实现类特有的扩展参数（如 session_id、mode_flags 等）

        Returns:
            ExecutionResult: 包含 stdout、stderr、exit_code 的执行结果
        """
        ...

    @abstractmethod
    async def version(self, timeout: int = 30) -> ExecutionResult:
        """获取代码助手 CLI 版本

        Args:
            timeout: 超时时间（秒），默认 30

        Returns:
            ExecutionResult: 包含 stdout、stderr、exit_code 的执行结果
        """
        ...
