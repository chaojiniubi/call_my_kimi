"""Kimi 模式统一指令处理模块

负责集中管理 Kimi 直连模式下的所有特殊指令：
- 帮助（kimi指令）
- 会话管理（新建、切换）
- 模式切换（思考、计划、自动、YOLO）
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
    后续对接其他 coder CLI 时，可继承/替换为对应的 CoderCommandHandler，
    但保持与 Orchestrator 的 action/message 接口契约不变。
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
    PLAN_ON_PATTERNS = {
        "开启计划模式",
        "打开计划模式",
        "计划模式 on",
        "计划模式 开",
    }
    PLAN_OFF_PATTERNS = {"关闭计划模式", "计划模式 off", "计划模式 关"}

    # 自动模式（完全自动）
    AUTO_ON_PATTERNS = {
        "开启自动模式",
        "打开自动模式",
        "自动模式 on",
        "自动模式 开",
        "完全自动模式 on",
        "auto on",
    }
    AUTO_OFF_PATTERNS = {
        "关闭自动模式",
        "自动模式 off",
        "自动模式 关",
        "完全自动模式 off",
        "auto off",
    }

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
        """解析并处理 Kimi 模式下的用户指令

        Args:
            user_id: 用户标识
            text: 用户输入文本
            pending_exit: 是否正在等待退出确认

        Returns:
            KimiCommandResult: 指令动作和回复文本
        """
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
            return self._toggle_mode(user_id, thinking_mode=True)
        if normalized in self._normalize(self.THINKING_OFF_PATTERNS):
            return self._toggle_mode(user_id, thinking_mode=False)

        # 计划模式
        if normalized in self._normalize(self.PLAN_ON_PATTERNS):
            return self._toggle_mode(user_id, plan_mode=True)
        if normalized in self._normalize(self.PLAN_OFF_PATTERNS):
            return self._toggle_mode(user_id, plan_mode=False)

        # 自动模式
        if normalized in self._normalize(self.AUTO_ON_PATTERNS):
            return self._toggle_mode(user_id, auto_mode=True)
        if normalized in self._normalize(self.AUTO_OFF_PATTERNS):
            return self._toggle_mode(user_id, auto_mode=False)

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
            "模式开关（YOLO 默认开启）：\n"
            "  开启思考模式 / 关闭思考模式\n"
            "  开启计划模式 / 关闭计划模式\n"
            "  开启自动模式 / 关闭自动模式\n\n"
            "其他：\n"
            "  退出kimi code — 退出直连模式\n\n"
            "当前模式可在对话中随时切换。"
        )

    def _toggle_mode(
        self,
        user_id: str,
        thinking_mode: bool | None = None,
        plan_mode: bool | None = None,
        auto_mode: bool | None = None,
    ) -> KimiCommandResult:
        """切换用户当前会话的模式标志"""
        session = self.state.get_kimi_session(user_id)
        if session is None:
            return KimiCommandResult(
                KimiCommandAction.NONE,
                message="当前不在 Kimi 直连模式中。",
            )

        parts = []
        if thinking_mode is not None:
            session.thinking_mode = thinking_mode
            parts.append(f"思考模式：{'开启' if thinking_mode else '关闭'}")
        if plan_mode is not None:
            session.plan_mode = plan_mode
            parts.append(f"计划模式：{'开启' if plan_mode else '关闭'}")
        if auto_mode is not None:
            session.auto_mode = auto_mode
            parts.append(f"自动模式：{'开启' if auto_mode else '关闭'}")

        status = self._build_status_line(session)
        return KimiCommandResult(
            KimiCommandAction.NONE,
            message=f"已切换：{', '.join(parts)}\n当前状态：{status}",
        )

    @staticmethod
    def _build_status_line(session: "KimiSession") -> str:
        """构建当前模式状态行"""
        flags = [
            "YOLO：开",  # 默认始终开启，暂不提供开关
            f"思考：{'开' if session.thinking_mode else '关'}",
            f"计划：{'开' if session.plan_mode else '关'}",
            f"自动：{'开' if session.auto_mode else '关'}",
        ]
        return " | ".join(flags)

    @staticmethod
    def _normalize(patterns: set[str]) -> set[str]:
        """规范化匹配模式，便于统一比较"""
        return {p.lower().replace(" ", "").replace("，", ",") for p in patterns}
