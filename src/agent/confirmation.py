"""用户确认机制模块

管理危险操作的待确认状态，支持确认、取消和超时清理。
"""

from dataclasses import dataclass
from time import time

from src.core.state import PendingApproval
from src.i18n import load_catalog
from src.i18n.catalog import PromptCatalog


@dataclass
class UserConfirmation:
    """用户确认管理器"""

    def __init__(
        self,
        timeout_seconds: float = 300.0,
        catalog: PromptCatalog | None = None,
    ):
        self.timeout = timeout_seconds
        self.catalog = catalog or load_catalog("zh")
        self._pending: dict[str, PendingApproval] = {}

    def request(
        self,
        user_id: str,
        tool_name: str,
        arguments: dict,
        description: str,
    ) -> PendingApproval:
        """登记一个待确认请求"""
        approval = PendingApproval(
            tool_name=tool_name,
            arguments=arguments,
            description=description,
        )
        self._pending[user_id] = approval
        return approval

    def get(self, user_id: str) -> PendingApproval | None:
        """获取用户的待确认请求，若已超时则清除"""
        approval = self._pending.get(user_id)
        if approval is None:
            return None
        if time() - approval.created_at > self.timeout:
            self.clear(user_id)
            return None
        return approval

    def check(self, user_id: str, user_input: str) -> PendingApproval | None:
        """检查用户输入是否针对 pending 操作"""
        return self.get(user_id)

    def is_approval(self, user_input: str) -> bool:
        """判断用户输入是否为确认"""
        return user_input.strip().lower() in self._approve_words()

    def is_denial(self, user_input: str) -> bool:
        """判断用户输入是否为拒绝"""
        return user_input.strip().lower() in self._deny_words()

    def _approve_words(self) -> set[str]:
        return {w.lower() for w in self.catalog.get_list("confirmation.approve_words")}

    def _deny_words(self) -> set[str]:
        return {w.lower() for w in self.catalog.get_list("confirmation.deny_words")}

    def approve(self, user_id: str) -> PendingApproval | None:
        """标记操作为已批准并返回"""
        approval = self._pending.pop(user_id, None)
        return approval

    def deny(self, user_id: str) -> PendingApproval | None:
        """标记操作为已拒绝并返回"""
        return self._pending.pop(user_id, None)

    def clear(self, user_id: str) -> None:
        """清除用户的 pending 状态"""
        self._pending.pop(user_id, None)
