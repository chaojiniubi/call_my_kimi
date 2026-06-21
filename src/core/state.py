"""状态管理模块

提供 StateManager 用于管理用户会话状态，包括：
- 待执行的复杂任务计划
- 用户最近操作的项目路径
"""

from src.models.message import Command


class StateManager:
    """状态管理器

    管理每个用户的会话状态，支持：
    - 设置/获取待执行的命令
    - 设置/获取最近操作的项目路径
    """

    def __init__(self):
        self._plans = {}
        self._last_projects = {}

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
