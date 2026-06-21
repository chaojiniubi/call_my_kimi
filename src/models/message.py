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


class Command(BaseModel):
    """从用户消息解析出的命令"""
    project: str
    task: str
    user_id: str

    @classmethod
    def from_message(cls, msg: IncomingMessage) -> "Command":
        """从IncomingMessage解析Command

        当前为占位实现，后续集成真实解析器。
        """
        return cls(project="call_my_kimi", task=msg.text, user_id=msg.user_id)


class ExecutionResult(BaseModel):
    """任务执行结果"""
    stdout: str
    stderr: str
    exit_code: int
    diff: str = ""


class OutgoingMessage(BaseModel):
    """发送给用户的回复消息"""
    user_id: str
    text: str
