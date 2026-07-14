"""Kimi 模式统一指令处理模块

负责集中管理 Kimi 直连模式下的所有特殊指令：
- 帮助（kimi指令）
- 会话管理（新建、切换）
- 模式开关（思考、计划、YOLO、Auto）
- 退出

所有匹配均通过关键词完成，不调用 LLM。
"""

from dataclasses import dataclass
from enum import Enum, auto
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.core.state import KimiSession, StateManager


class KimiCommandAction(Enum):
    """Kimi 模式指令动作"""

    NONE = auto()
    HELP = auto()
    NEW_SESSION = auto()
    SWITCH_SESSION = auto()
    TOGGLE_THINKING = auto()
    TOGGLE_PLAN = auto()
    TOGGLE_YOLO = auto()
    TOGGLE_AUTO = auto()
    FORCE_EXIT = auto()  # 强制退出（如「退出kimi code」），立即执行
    EXIT = auto()  # 模糊退出（如「退出」），需要用户确认
    EXIT_CONFIRM = auto()
    EXIT_CANCEL = auto()


@dataclass
class KimiCommandResult:
    """指令处理结果"""

    action: KimiCommandAction
    message: str = ""


class KimiCommandHandler:
    """Kimi 模式指令处理器

    集中维护 Kimi 直连模式下的用户指令解析、模式状态切换与帮助文本。
    """

    # 帮助指令
    HELP_PATTERNS = {
        "kimi指令",
        "kimi 指令",
        "kimi命令",
        "kimi 命令",
        "kimi 帮助",
        "kimi帮助",
        "kimi help",
    }

    # 会话管理
    NEW_SESSION_PATTERNS = {"新建会话", "新会话", "开启新会话"}
    SWITCH_SESSION_PATTERNS = {"切换会话", "历史会话", "换会话", "查看会话"}

    # 思考模式
    THINKING_ON_PATTERNS = {
        "开启思考模式",
        "打开思考模式",
        "思考模式 on",
        "思考模式 开",
    }
    THINKING_OFF_PATTERNS = {"关闭思考模式", "思考模式 off", "思考模式 关"}

    # 计划模式
    PLAN_ON_PATTERNS = {"开启计划模式", "打开计划模式", "计划模式 on", "计划模式 开"}
    PLAN_OFF_PATTERNS = {"关闭计划模式", "计划模式 off", "计划模式 关"}

    # YOLO 模式
    YOLO_ON_PATTERNS = {"开启yolo", "打开yolo", "yolo on", "yolo 开", "开启yolo模式"}
    YOLO_OFF_PATTERNS = {"关闭yolo", "yolo off", "yolo 关", "关闭yolo模式"}

    # Auto 模式
    AUTO_ON_PATTERNS = {"开启auto", "打开auto", "auto on", "auto 开", "开启自动模式", "打开自动模式"}
    AUTO_OFF_PATTERNS = {"关闭auto", "auto off", "auto 关", "关闭自动模式"}

    # 强制退出（明确包含 kimi 的短语），立即执行不确认
    FORCE_EXIT_PATTERNS = {
        "退出kimi code",
        "退出kimi",
        "退出 kimi",
        "结束kimi",
        "结束 kimi",
        "关闭kimi",
        "关闭 kimi",
    }
    # 模糊退出，需要用户确认
    AMBIGUOUS_EXIT_PATTERNS = {"退出", "结束", "关闭"}
    EXIT_CONFIRM_PATTERNS = {"确认", "确定", "是的", "是", "退出"}
    EXIT_CANCEL_PATTERNS = {"取消", "不了", "否", "不", "继续"}

    def __init__(self, state: "StateManager"):
        self.state = state

    def handle(
        self,
        user_id: str,
        text: str,
        pending_exit: bool = False,
    ) -> KimiCommandResult:
        """解析并处理 Kimi 模式下的用户指令"""
        normalized = text.strip().lower().replace(" ", "").replace("，", ",")

        # 优先处理待确认的退出
        if pending_exit:
            if normalized in self._normalize(self.EXIT_CONFIRM_PATTERNS):
                return KimiCommandResult(KimiCommandAction.EXIT_CONFIRM)
            if normalized in self._normalize(self.EXIT_CANCEL_PATTERNS):
                return KimiCommandResult(KimiCommandAction.EXIT_CANCEL)
            return KimiCommandResult(
                KimiCommandAction.NONE,
                message="请回复「确认」退出，或「取消」继续。",
            )

        # 帮助
        if normalized in self._normalize(self.HELP_PATTERNS):
            return KimiCommandResult(
                KimiCommandAction.HELP,
                message=self.get_help_text(),
            )

        # 新建会话
        if normalized in self._normalize(self.NEW_SESSION_PATTERNS):
            return KimiCommandResult(KimiCommandAction.NEW_SESSION)

        # 切换会话
        if normalized in self._normalize(self.SWITCH_SESSION_PATTERNS):
            return KimiCommandResult(KimiCommandAction.SWITCH_SESSION)

        # 思考模式
        if normalized in self._normalize(self.THINKING_ON_PATTERNS):
            return self._toggle_thinking(user_id, True)
        if normalized in self._normalize(self.THINKING_OFF_PATTERNS):
            return self._toggle_thinking(user_id, False)

        # 计划模式
        if normalized in self._normalize(self.PLAN_ON_PATTERNS):
            return self._toggle_plan(user_id, True)
        if normalized in self._normalize(self.PLAN_OFF_PATTERNS):
            return self._toggle_plan(user_id, False)

        # YOLO 模式
        if normalized in self._normalize(self.YOLO_ON_PATTERNS):
            return self._toggle_yolo(user_id, True)
        if normalized in self._normalize(self.YOLO_OFF_PATTERNS):
            return self._toggle_yolo(user_id, False)

        # Auto 模式
        if normalized in self._normalize(self.AUTO_ON_PATTERNS):
            return self._toggle_auto(user_id, True)
        if normalized in self._normalize(self.AUTO_OFF_PATTERNS):
            return self._toggle_auto(user_id, False)

        # 强制退出（明确提到 kimi）
        if normalized in self._normalize(self.FORCE_EXIT_PATTERNS):
            return KimiCommandResult(KimiCommandAction.FORCE_EXIT)

        # 模糊退出（仅「退出/结束/关闭」），需要确认
        if normalized in self._normalize(self.AMBIGUOUS_EXIT_PATTERNS):
            return KimiCommandResult(KimiCommandAction.EXIT)

        return KimiCommandResult(KimiCommandAction.NONE)

    def get_help_text(self) -> str:
        """生成 Kimi 指令帮助文本"""
        return (
            "「kimi指令」列表：\n\n"
            "会话管理：\n"
            "  新建会话 — 开启一个全新的 Kimi 会话\n"
            "  切换会话 — 查看并切换到历史会话\n\n"
            "模式开关（当前会话生效）：\n"
            "  开启思考模式 / 关闭思考模式\n"
            "  开启计划模式 / 关闭计划模式\n"
            "  开启YOLO / 关闭YOLO（自动批准普通工具调用）\n"
            "  开启Auto / 关闭Auto（完全自动，忽略提问）\n\n"
            "其他：\n"
            "  退出kimi code — 退出直连模式\n\n"
            "当前模式可在对话中随时切换。"
        )

    def _require_session(self, user_id: str) -> "KimiSession | None":
        session = self.state.get_kimi_session(user_id)
        if session is None:
            return None
        return session

    def _toggle_thinking(self, user_id: str, thinking_mode: bool) -> KimiCommandResult:
        session = self._require_session(user_id)
        if session is None:
            return self._not_in_kimi_mode()
        session.thinking_mode = thinking_mode
        return self._status_result(session, "思考模式", thinking_mode)

    def _toggle_plan(self, user_id: str, plan_mode: bool) -> KimiCommandResult:
        session = self._require_session(user_id)
        if session is None:
            return self._not_in_kimi_mode()
        session.plan_mode = plan_mode
        return self._status_result(session, "计划模式", plan_mode)

    def _toggle_yolo(self, user_id: str, yolo_mode: bool) -> KimiCommandResult:
        session = self._require_session(user_id)
        if session is None:
            return self._not_in_kimi_mode()
        session.yolo_mode = yolo_mode
        if yolo_mode:
            session.auto_mode = False
        return self._status_result(session, "YOLO 模式", yolo_mode)

    def _toggle_auto(self, user_id: str, auto_mode: bool) -> KimiCommandResult:
        session = self._require_session(user_id)
        if session is None:
            return self._not_in_kimi_mode()
        session.auto_mode = auto_mode
        if auto_mode:
            session.yolo_mode = False
        return self._status_result(session, "Auto 模式", auto_mode)

    @staticmethod
    def _status_result(session: "KimiSession", name: str, value: bool) -> KimiCommandResult:
        status = KimiCommandHandler._build_status_line(session)
        return KimiCommandResult(
            KimiCommandAction.NONE,
            message=f"已切换：{name}：{'开启' if value else '关闭'}\n当前状态：{status}",
        )

    @staticmethod
    def _not_in_kimi_mode() -> KimiCommandResult:
        return KimiCommandResult(
            KimiCommandAction.NONE,
            message="当前不在 Kimi 直连模式中。",
        )

    @staticmethod
    def _build_status_line(session: "KimiSession") -> str:
        """构建当前模式状态行"""
        modes = []
        modes.append("思考：开" if session.thinking_mode else "思考：关")
        if session.plan_mode:
            modes.append("计划：开")
        if session.auto_mode:
            modes.append("Auto：开")
        elif session.yolo_mode:
            modes.append("YOLO：开")
        else:
            modes.append("权限：手动")
        return "、".join(modes)

    @staticmethod
    def _normalize(patterns: set[str]) -> set[str]:
        """规范化匹配模式，便于统一比较"""
        return {p.lower().replace(" ", "").replace("，", ",") for p in patterns}
