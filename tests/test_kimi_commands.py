"""KimiCommandHandler 单元测试

验证 Kimi 直连模式下的统一指令解析、思考模式切换与帮助文本。
"""

import pytest
from unittest.mock import MagicMock

from src.core.kimi_commands import KimiCommandAction, KimiCommandHandler
from src.core.state import StateManager
from src.i18n import load_catalog


@pytest.fixture
def state():
    return StateManager(storage_dir="/tmp/test_kimi_commands_state")


@pytest.fixture
def handler(state):
    return KimiCommandHandler(state, load_catalog("zh"))


@pytest.fixture
def session(state):
    state.set_kimi_session("u1", "proj", "/workspace/proj")
    return state.get_kimi_session("u1")


class TestHelpCommand:
    """帮助指令"""

    def test_kimi指令_returns_help(self, handler):
        result = handler.handle("u1", "kimi指令")
        assert result.action == KimiCommandAction.HELP
        assert "新建会话" in result.message
        assert "思考模式" in result.message

    def test_kimi_help_returns_help(self, handler):
        result = handler.handle("u1", "kimi help")
        assert result.action == KimiCommandAction.HELP


class TestSessionCommands:
    """会话管理指令"""

    def test_new_session(self, handler):
        result = handler.handle("u1", "新建会话")
        assert result.action == KimiCommandAction.NEW_SESSION

    def test_switch_session(self, handler):
        result = handler.handle("u1", "切换会话")
        assert result.action == KimiCommandAction.SWITCH_SESSION


class TestThinkingMode:
    """思考模式开关"""

    def test_thinking_on(self, handler, session):
        result = handler.handle("u1", "开启思考模式")
        assert result.action == KimiCommandAction.NONE
        assert "思考模式：开启" in result.message
        assert session.thinking_mode is True

    def test_thinking_off(self, handler, session):
        session.thinking_mode = True
        result = handler.handle("u1", "关闭思考模式")
        assert "思考模式：关闭" in result.message
        assert session.thinking_mode is False

    def test_toggle_status_shows_thinking(self, handler, session):
        result = handler.handle("u1", "开启思考模式")
        assert "思考：开" in result.message

    def test_toggle_without_session_returns_message(self, handler):
        result = handler.handle("u1", "开启思考模式")
        assert result.action == KimiCommandAction.NONE
        assert "不在 Kimi 直连模式中" in result.message


class TestExitCommands:
    """退出指令"""

    def test_force_exit(self, handler):
        result = handler.handle("u1", "退出kimi code")
        assert result.action == KimiCommandAction.FORCE_EXIT

    def test_ambiguous_exit_triggers_pending(self, handler):
        result = handler.handle("u1", "退出")
        assert result.action == KimiCommandAction.EXIT

    def test_exit_confirm(self, handler):
        result = handler.handle("u1", "确认", pending_exit=True)
        assert result.action == KimiCommandAction.EXIT_CONFIRM

    def test_exit_cancel(self, handler):
        result = handler.handle("u1", "取消", pending_exit=True)
        assert result.action == KimiCommandAction.EXIT_CANCEL

    def test_exit_pending_unknown_input(self, handler):
        result = handler.handle("u1", "随便说点", pending_exit=True)
        assert result.action == KimiCommandAction.NONE
        assert "请回复「确认」退出" in result.message


class TestPlanMode:
    """计划模式开关"""

    def test_plan_on(self, handler, session):
        result = handler.handle("u1", "开启计划模式")
        assert "计划模式：开启" in result.message
        assert session.plan_mode is True

    def test_plan_off(self, handler, session):
        session.plan_mode = True
        result = handler.handle("u1", "关闭计划模式")
        assert "计划模式：关闭" in result.message
        assert session.plan_mode is False


class TestYoloMode:
    """YOLO 模式开关"""

    def test_yolo_on(self, handler, session):
        result = handler.handle("u1", "开启yolo")
        assert "YOLO 模式：开启" in result.message
        assert session.yolo_mode is True
        assert session.auto_mode is False

    def test_yolo_off(self, handler, session):
        session.yolo_mode = True
        result = handler.handle("u1", "关闭yolo")
        assert "YOLO 模式：关闭" in result.message
        assert session.yolo_mode is False


class TestAutoMode:
    """Auto 模式开关"""

    def test_auto_on(self, handler, session):
        result = handler.handle("u1", "开启auto")
        assert "Auto 模式：开启" in result.message
        assert session.auto_mode is True
        assert session.yolo_mode is False

    def test_auto_off(self, handler, session):
        session.auto_mode = True
        result = handler.handle("u1", "关闭auto")
        assert "Auto 模式：关闭" in result.message
        assert session.auto_mode is False


class TestUnknownCommand:
    """未知指令"""

    def test_unknown_returns_none(self, handler):
        result = handler.handle("u1", "帮我改下代码")
        assert result.action == KimiCommandAction.NONE
        assert result.message == ""
