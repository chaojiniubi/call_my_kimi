"""状态管理模块

提供 StateManager 用于管理用户会话状态，包括：
- 待执行的复杂任务计划
- 用户最近操作的项目路径
- 待用户确认的危险操作
"""

from dataclasses import dataclass, field
from time import time

from src.models.message import Command


@dataclass
class PendingApproval:
    """待用户确认的操作"""

    tool_name: str
    arguments: dict
    description: str
    created_at: float = field(default_factory=time)


@dataclass
class KimiSession:
    """Kimi 直连会话状态"""

    project: str
    project_path: str
    started_at: float = field(default_factory=time)


class StateManager:
    """状态管理器

    管理每个用户的会话状态，支持：
    - 设置/获取待执行的命令
    - 设置/获取最近操作的项目路径
    - 设置/获取待确认的危险操作
    - 设置/获取 Kimi 直连会话
    """

    def __init__(self):
        self._plans = {}
        self._last_projects = {}
        self._pending_approvals = {}
        self._kimi_sessions = {}

    def set_pending(self, user_id: str, cmd: Command) -> None:
        """设置用户待执行的命令"""
        self._plans[user_id] = cmd

    def get_pending(self, user_id: str) -> Command | None:
        """获取并移除用户待执行的命令"""
        return self._plans.pop(user_id, None)

    def set_last_project(self, user_id: str, path: str) -> None:
        """设置用户最近操作的项目路径"""
        self._last_projects[user_id] = path

    def get_last_project(self, user_id: str) -> str | None:
        """获取用户最近操作的项目路径"""
        return self._last_projects.get(user_id)

    def set_pending_approval(self, user_id: str, approval: PendingApproval) -> None:
        """设置用户待确认的操作"""
        self._pending_approvals[user_id] = approval

    def get_pending_approval(self, user_id: str) -> PendingApproval | None:
        """获取用户待确认的操作"""
        return self._pending_approvals.get(user_id)

    def clear_pending_approval(self, user_id: str) -> None:
        """清除用户待确认的操作"""
        self._pending_approvals.pop(user_id, None)

    def set_kimi_session(self, user_id: str, project: str, project_path: str) -> None:
        """设置用户的 Kimi 直连会话"""
        self._kimi_sessions[user_id] = KimiSession(
            project=project,
            project_path=project_path,
        )

    def get_kimi_session(self, user_id: str) -> KimiSession | None:
        """获取用户的 Kimi 直连会话"""
        return self._kimi_sessions.get(user_id)

    def clear_kimi_session(self, user_id: str) -> None:
        """清除用户的 Kimi 直连会话"""
        self._kimi_sessions.pop(user_id, None)
