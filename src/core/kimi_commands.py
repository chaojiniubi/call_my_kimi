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
    from src.i18n.catalog import PromptCatalog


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

    def __init__(self, state: "StateManager", catalog: "PromptCatalog"):
        self.state = state
        self.catalog = catalog

        # 帮助指令
        self.help_patterns = self._pattern_set("commands.kimi.help_patterns")
        # 会话管理
        self.new_session_patterns = self._pattern_set("commands.kimi.new_session_patterns")
        self.switch_session_patterns = self._pattern_set("commands.kimi.switch_session_patterns")
        # 思考模式
        self.thinking_on_patterns = self._pattern_set("commands.kimi.thinking_on_patterns")
        self.thinking_off_patterns = self._pattern_set("commands.kimi.thinking_off_patterns")
        # 计划模式
        self.plan_on_patterns = self._pattern_set("commands.kimi.plan_on_patterns")
        self.plan_off_patterns = self._pattern_set("commands.kimi.plan_off_patterns")
        # YOLO 模式
        self.yolo_on_patterns = self._pattern_set("commands.kimi.yolo_on_patterns")
        self.yolo_off_patterns = self._pattern_set("commands.kimi.yolo_off_patterns")
        # Auto 模式
        self.auto_on_patterns = self._pattern_set("commands.kimi.auto_on_patterns")
        self.auto_off_patterns = self._pattern_set("commands.kimi.auto_off_patterns")
        # 强制退出（明确提到 kimi），立即执行不确认
        self.force_exit_patterns = self._pattern_set("commands.kimi.force_exit_patterns")
        # 模糊退出，需要用户确认
        self.ambiguous_exit_patterns = self._pattern_set("commands.kimi.ambiguous_exit_patterns")
        self.exit_confirm_patterns = self._pattern_set("commands.kimi.exit_confirm_patterns")
        self.exit_cancel_patterns = self._pattern_set("commands.kimi.exit_cancel_patterns")

    def _pattern_set(self, key: str) -> set[str]:
        """从 catalog 读取模式列表并返回规范化集合"""
        return self._normalize(set(self.catalog.get_list(key)))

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
            if normalized in self.exit_confirm_patterns:
                return KimiCommandResult(KimiCommandAction.EXIT_CONFIRM)
            if normalized in self.exit_cancel_patterns:
                return KimiCommandResult(KimiCommandAction.EXIT_CANCEL)
            return KimiCommandResult(
                KimiCommandAction.NONE,
                message=self.catalog.get("commands.kimi.exit_pending_hint"),
            )

        # 帮助
        if normalized in self.help_patterns:
            return KimiCommandResult(
                KimiCommandAction.HELP,
                message=self.get_help_text(),
            )

        # 新建会话
        if normalized in self.new_session_patterns:
            return KimiCommandResult(KimiCommandAction.NEW_SESSION)

        # 切换会话
        if normalized in self.switch_session_patterns:
            return KimiCommandResult(KimiCommandAction.SWITCH_SESSION)

        # 思考模式
        if normalized in self.thinking_on_patterns:
            return self._toggle_thinking(user_id, True)
        if normalized in self.thinking_off_patterns:
            return self._toggle_thinking(user_id, False)

        # 计划模式
        if normalized in self.plan_on_patterns:
            return self._toggle_plan(user_id, True)
        if normalized in self.plan_off_patterns:
            return self._toggle_plan(user_id, False)

        # YOLO 模式
        if normalized in self.yolo_on_patterns:
            return self._toggle_yolo(user_id, True)
        if normalized in self.yolo_off_patterns:
            return self._toggle_yolo(user_id, False)

        # Auto 模式
        if normalized in self.auto_on_patterns:
            return self._toggle_auto(user_id, True)
        if normalized in self.auto_off_patterns:
            return self._toggle_auto(user_id, False)

        # 强制退出（明确提到 kimi）
        if normalized in self.force_exit_patterns:
            return KimiCommandResult(KimiCommandAction.FORCE_EXIT)

        # 模糊退出（仅「退出/结束/关闭」），需要确认
        if normalized in self.ambiguous_exit_patterns:
            return KimiCommandResult(KimiCommandAction.EXIT)

        return KimiCommandResult(KimiCommandAction.NONE)

    def get_help_text(self) -> str:
        """生成 Kimi 指令帮助文本"""
        return self.catalog.get("commands.kimi.help_text")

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
        name = self.catalog.get("commands.kimi.status_thinking_name", default="思考模式")
        return self._status_result(session, name, thinking_mode)

    def _toggle_plan(self, user_id: str, plan_mode: bool) -> KimiCommandResult:
        session = self._require_session(user_id)
        if session is None:
            return self._not_in_kimi_mode()
        session.plan_mode = plan_mode
        name = self.catalog.get("commands.kimi.status_plan_name", default="计划模式")
        return self._status_result(session, name, plan_mode)

    def _toggle_yolo(self, user_id: str, yolo_mode: bool) -> KimiCommandResult:
        session = self._require_session(user_id)
        if session is None:
            return self._not_in_kimi_mode()
        session.yolo_mode = yolo_mode
        if yolo_mode:
            session.auto_mode = False
        name = self.catalog.get("commands.kimi.status_yolo_name", default="YOLO 模式")
        return self._status_result(session, name, yolo_mode)

    def _toggle_auto(self, user_id: str, auto_mode: bool) -> KimiCommandResult:
        session = self._require_session(user_id)
        if session is None:
            return self._not_in_kimi_mode()
        session.auto_mode = auto_mode
        if auto_mode:
            session.yolo_mode = False
        name = self.catalog.get("commands.kimi.status_auto_name", default="Auto 模式")
        return self._status_result(session, name, auto_mode)

    def _status_result(self, session: "KimiSession", name: str, value: bool) -> KimiCommandResult:
        status = self._build_status_line(session)
        state = (
            self.catalog.get("commands.kimi.toggle_on")
            if value
            else self.catalog.get("commands.kimi.toggle_off")
        )
        return KimiCommandResult(
            KimiCommandAction.NONE,
            message=self.catalog.get(
                "commands.kimi.toggled",
                name=name,
                state=state,
                status=status,
            ),
        )

    def _not_in_kimi_mode(self) -> KimiCommandResult:
        return KimiCommandResult(
            KimiCommandAction.NONE,
            message=self.catalog.get("commands.kimi.not_in_mode"),
        )

    def _build_status_line(self, session: "KimiSession") -> str:
        """构建当前模式状态行"""
        modes = []
        on = self.catalog.get("commands.kimi.status_on")
        off = self.catalog.get("commands.kimi.status_off")
        modes.append(
            self.catalog.get("commands.kimi.status_thinking", state=on if session.thinking_mode else off)
        )
        if session.plan_mode:
            modes.append(self.catalog.get("commands.kimi.status_plan", state=on))
        if session.auto_mode:
            modes.append(self.catalog.get("commands.kimi.status_auto", state=on))
        elif session.yolo_mode:
            modes.append(self.catalog.get("commands.kimi.status_yolo", state=on))
        else:
            modes.append(self.catalog.get("commands.kimi.status_manual"))
        return "、".join(modes)

    @staticmethod
    def _normalize(patterns: set[str]) -> set[str]:
        """规范化匹配模式，便于统一比较"""
        return {p.lower().replace(" ", "").replace("，", ",") for p in patterns}
