"""上下文管理模块测试"""

import pytest

from src.agent.context_manager import AgentContextMonitor, ContextManager, KimiModeTracker
from src.agent.memory import ConversationMemory


class TestAgentContextMonitor:
    """主 Agent 上下文监控测试"""

    def test_estimate_tokens(self):
        """token 估算应基于字符数"""
        monitor = AgentContextMonitor(max_tokens=1000)
        assert monitor.estimate_tokens("hello") == 10  # 5 * 2.0
        assert monitor.estimate_tokens("你好") == 4  # 2 * 2.0

    def test_check_empty_memory(self):
        """空记忆应返回 0% 使用率"""
        monitor = AgentContextMonitor(max_tokens=1000)
        memory = ConversationMemory()
        status = monitor.check(memory)
        assert status.usage_percent == 0.0
        assert not status.warning_triggered

    def test_check_with_messages(self):
        """有消息时应正确计算使用率"""
        monitor = AgentContextMonitor(max_tokens=1000)
        memory = ConversationMemory(system_prompt="你是一个助手")
        memory.add_user("你好")
        memory.add_assistant("你好！")

        status = monitor.check(memory)
        assert status.message_count == 3  # system + user + assistant
        assert status.usage_percent > 0
        assert not status.warning_triggered

    def test_warning_triggered_at_threshold(self):
        """达到阈值时应触发预警"""
        monitor = AgentContextMonitor(max_tokens=100)
        memory = ConversationMemory()

        # 添加足够多的消息触发 80% 阈值（80 tokens）
        for i in range(20):
            memory.add_user(f"消息{i}" * 10)

        status = monitor.check(memory)
        assert status.warning_triggered
        assert status.usage_percent >= 0.8

    def test_warning_not_triggered_below_threshold(self):
        """低于阈值时不应触发预警"""
        monitor = AgentContextMonitor(max_tokens=10000)
        memory = ConversationMemory()
        memory.add_user("短消息")

        status = monitor.check(memory)
        assert not status.warning_triggered

    def test_warning_reset_after_compact(self):
        """压缩后应重置预警标志"""
        monitor = AgentContextMonitor(max_tokens=100)
        memory = ConversationMemory()

        # 触发预警
        for i in range(20):
            memory.add_user(f"消息{i}" * 10)
        status = monitor.check(memory)
        assert status.warning_triggered

        # 清空记忆（模拟压缩）
        monitor.clear(memory)
        status = monitor.check(memory)
        assert not status.warning_triggered

    def test_get_warning_message(self):
        """预警消息应包含使用量信息"""
        monitor = AgentContextMonitor(max_tokens=1000)
        memory = ConversationMemory()
        for i in range(50):
            memory.add_user(f"长消息内容{i}" * 20)

        status = monitor.check(memory)
        msg = monitor.get_warning_message(status)
        assert "预警" in msg
        assert "tokens" in msg
        assert str(int(status.usage_percent * 100)) in msg

    def test_clear_memory(self):
        """清空应保留 system prompt"""
        monitor = AgentContextMonitor()
        memory = ConversationMemory(system_prompt="系统提示")
        memory.add_user("用户消息")

        monitor.clear(memory)
        assert len(memory.messages) == 1
        assert memory.messages[0].role == "system"
        assert memory.messages[0].content == "系统提示"


class TestKimiModeTracker:
    """Kimi 模式交互追踪测试"""

    def test_no_check_before_threshold(self):
        """前 9 次交互不应返回检查提示"""
        tracker = KimiModeTracker()
        for i in range(9):
            result = tracker.track("u1")
            assert result is None

    def test_first_check_at_10(self):
        """第 10 次应返回检查提示"""
        tracker = KimiModeTracker()
        for i in range(9):
            tracker.track("u1")

        result = tracker.track("u1")
        assert result is not None
        assert "系统检查" in result

    def test_repeat_check_every_5(self):
        """之后每 5 次应返回检查提示"""
        tracker = KimiModeTracker()

        # 到达第 10 次
        for i in range(10):
            tracker.track("u1")

        # 第 11-14 次不应返回
        for i in range(4):
            result = tracker.track("u1")
            assert result is None

        # 第 15 次应返回
        result = tracker.track("u1")
        assert result is not None

    def test_user_isolation(self):
        """不同用户应独立计数"""
        tracker = KimiModeTracker()

        # u1 到达第 10 次
        for i in range(9):
            tracker.track("u1")
        assert tracker.track("u1") is not None

        # u2 仍在第 1 次
        assert tracker.track("u2") is None

    def test_reset(self):
        """重置后应清空计数"""
        tracker = KimiModeTracker()
        for i in range(15):
            tracker.track("u1")

        tracker.reset("u1")
        assert tracker.get_count("u1") == 0
        assert tracker.track("u1") is None


class TestContextManager:
    """统一上下文管理器测试"""

    def test_check_agent(self):
        """应代理到 AgentContextMonitor"""
        manager = ContextManager(max_tokens=100)
        memory = ConversationMemory()
        for i in range(20):
            memory.add_user(f"消息{i}" * 10)

        status = manager.check_agent(memory)
        assert status.warning_triggered

    def test_track_kimi(self):
        """应代理到 KimiModeTracker"""
        manager = ContextManager()

        for i in range(9):
            assert manager.track_kimi("u1") is None

        result = manager.track_kimi("u1")
        assert result is not None

    def test_reset_kimi(self):
        """重置 Kimi 计数"""
        manager = ContextManager()
        for i in range(10):
            manager.track_kimi("u1")

        manager.reset_kimi("u1")
        assert manager.track_kimi("u1") is None
