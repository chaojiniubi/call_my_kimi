"""消息模型模块

定义系统中使用的各类消息模型，包括：
- IncomingMessage: 接收到的用户消息
- Command: 从用户消息解析出的命令
- ExecutionResult: 任务执行结果
- OutgoingMessage: 发送给用户的回复消息
"""

from pydantic import BaseModel


class IncomingMessage(BaseModel):
    """接收到的用户消息"""
    user_id: str
    text: str
    message_id: str = ""
    image_paths: list[str] = []
    video_paths: list[str] = []
    chat_type: str = "c2c"      # 聊天类型：c2c / group / p2p 等，供适配器 send 时路由
    chat_id: str = ""           # 群聊/频道等场景下的会话 ID


class Command(BaseModel):
    """从用户消息解析出的命令"""
    project: str
    task: str
    user_id: str

    @classmethod
    def from_message(cls, msg: IncomingMessage) -> "Command | None":
        """从IncomingMessage解析Command

        使用 CommandParser 进行真实解析，解析失败返回 None。
        采用局部导入避免循环依赖。
        """
        from src.core.parser import CommandParser
        return CommandParser().parse(msg.text, msg.user_id)


class ExecutionResult(BaseModel):
    """任务执行结果"""
    stdout: str
    stderr: str
    exit_code: int
    diff: str = ""
    session_id: str | None = None  # Kimi CLI 返回的 session ID（仅 prompt 模式有效）


class OutgoingMessage(BaseModel):
    """发送给用户的回复消息"""
    user_id: str
    text: str
    chat_type: str = "c2c"      # 聊天类型，由适配器接收消息时填充并透传
    chat_id: str = ""           # 群聊/频道等场景下的会话 ID
