"""状态管理器测试模块

测试 StateManager 的核心功能：
- 待执行命令的存储与获取（一次性消费）
- 最近项目路径的存储与获取
"""

from src.core.state import StateManager
from src.models.message import Command


def test_pending_plan_roundtrip():
    """测试待执行命令的完整流程：设置 -> 获取 -> 消费"""
    s = StateManager()
    cmd = Command(project="p", task="t", user_id="u")
    s.set_pending("u", cmd)
    assert s.get_pending("u") == cmd
    assert s.get_pending("u") is None


def test_last_project():
    """测试最近项目路径的存储与获取"""
    s = StateManager()
    s.set_last_project("u", "/tmp/p")
    assert s.get_last_project("u") == "/tmp/p"
