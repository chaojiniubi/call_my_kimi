"""消息模型测试模块"""

from src.models.message import IncomingMessage, Command, ExecutionResult, OutgoingMessage


def test_parse_command():
    """测试从IncomingMessage解析Command"""
    msg = IncomingMessage(user_id="ou_1", text="帮我把 call_my_kimi 的 README 写完整")
    cmd = Command.from_message(msg)
    assert cmd.project == "call_my_kimi"
    assert "README" in cmd.task


def test_incoming_message_defaults():
    """测试IncomingMessage默认值"""
    msg = IncomingMessage(user_id="ou_1", text="hello")
    assert msg.message_id == ""


def test_execution_result_defaults():
    """测试ExecutionResult默认值"""
    result = ExecutionResult(stdout="ok", stderr="", exit_code=0)
    assert result.diff == ""


def test_outgoing_message():
    """测试OutgoingMessage基本功能"""
    msg = OutgoingMessage(user_id="ou_1", text="任务已完成")
    assert msg.user_id == "ou_1"
    assert msg.text == "任务已完成"
