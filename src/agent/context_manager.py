"""统一上下文管理模块

同时服务主 Agent 模式和 Kimi 直连模式的上下文监控需求。
"""

from dataclasses import dataclass

from src.agent.memory import ChatMessage, ConversationMemory
from src.i18n import load_catalog
from src.i18n.catalog import PromptCatalog


@dataclass
class ContextStatus:
    """上下文状态报告"""

    current_tokens: int
    max_tokens: int
    usage_percent: float
    message_count: int
    warning_triggered: bool


class AgentContextMonitor:
    """主 Agent 上下文监控器

    基于 token 估算监控对话历史使用量。
    """

    # 默认上下文窗口大小（tokens）
    DEFAULT_CONTEXT_WINDOW = 128000

    # 预警阈值（百分比）
    WARNING_THRESHOLD = 0.8

    # 中文/英文平均 token 比例估算（保守值）
    TOKENS_PER_CHAR = 2.0

    def __init__(
        self,
        max_tokens: int | None = None,
        warning_threshold: float | None = None,
        catalog: PromptCatalog | None = None,
    ):
        self.max_tokens = max_tokens or self.DEFAULT_CONTEXT_WINDOW
        threshold = warning_threshold or self.WARNING_THRESHOLD
        self.warning_threshold = int(self.max_tokens * threshold)
        self._warning_sent = False
        self.catalog = catalog or load_catalog("zh")

    def estimate_tokens(self, text: str) -> int:
        """估算文本的 token 数量

        使用字符数 * 系数进行保守估算。
        实际 token 数取决于具体 tokenizer，这里是近似值。
        """
        return int(len(text) * self.TOKENS_PER_CHAR)

    def check(self, memory: ConversationMemory) -> ContextStatus:
        """检查对话记忆的上下文使用情况

        Args:
            memory: 对话记忆对象

        Returns:
            ContextStatus: 上下文状态报告
        """
        total_chars = 0
        for msg in memory.messages:
            total_chars += len(msg.content or "")
            # tool_calls 也占用上下文
            if msg.tool_calls:
                for tc in msg.tool_calls:
                    total_chars += len(str(tc))

        estimated_tokens = self.estimate_tokens(" " * total_chars)
        usage_percent = estimated_tokens / self.max_tokens if self.max_tokens > 0 else 0.0

        # 检查是否触发预警
        warning_triggered = False
        if estimated_tokens >= self.warning_threshold and not self._warning_sent:
            warning_triggered = True
            self._warning_sent = True
        elif estimated_tokens < self.warning_threshold * 0.5:
            # 重置预警标志（如果上下文被压缩后低于50%）
            self._warning_sent = False

        return ContextStatus(
            current_tokens=estimated_tokens,
            max_tokens=self.max_tokens,
            usage_percent=usage_percent,
            message_count=len(memory.messages),
            warning_triggered=warning_triggered,
        )

    def get_warning_message(self, status: ContextStatus) -> str:
        """生成预警消息"""
        percent = int(status.usage_percent * 100)
        return self.catalog.get(
            "context.warning_message",
            percent=percent,
            current_tokens=status.current_tokens,
            max_tokens=status.max_tokens,
        )

    async def compact(self, memory: ConversationMemory, llm_client) -> str:
        """压缩对话记忆"""
        messages = memory.to_litellm_messages()
        if len(messages) <= 2:
            return self.catalog.get("context.short_history")

        # 保留 system prompt
        system_content = None
        if messages and messages[0].get("role") == "system":
            system_content = messages[0].get("content", "")

        # 构建压缩提示
        history_text = "\n".join(
            f"{m['role']}: {m.get('content', '')}"
            for m in messages
            if m.get("role") != "system" and m.get("content")
        )

        if not history_text.strip():
            return self.catalog.get("context.no_history")

        prompt = self.catalog.get("context.compact_prompt", history=history_text[:4000])

        try:
            summary = await llm_client.ask(prompt)
        except Exception:
            summary = self.catalog.get("context.compact_failed")

        # 清空记忆并设置摘要
        memory.clear()
        if system_content:
            memory.messages.append(ChatMessage(role="system", content=system_content))
        memory.add_assistant(
            self.catalog.get("context.history_summary_prefix") + summary
        )

        self._warning_sent = False

        return summary

    def clear(self, memory: ConversationMemory) -> None:
        """清空对话记忆（保留 system prompt）"""
        memory.clear()
        self._warning_sent = False


class KimiModeTracker:
    """Kimi 直连模式交互追踪器

    通过交互计数间接监控上下文使用情况。
    定期插入系统提示让 Kimi Code CLI 自检上下文状态。
    """

    # 首次检查交互次数
    FIRST_CHECK = 10

    # 后续检查间隔
    REPEAT_CHECK = 5

    def __init__(self, catalog: PromptCatalog | None = None):
        self.catalog = catalog or load_catalog("zh")
        self._counts: dict[str, int] = {}  # 用户交互计数

    @property
    def CHECK_PROMPT(self) -> str:
        return self.catalog.get("context.kimi_check_prompt")

    def track(self, user_id: str) -> str | None:
        """记录一次交互，返回需要插入的上下文检查提示（如果有）"""
        count = self._counts.get(user_id, 0) + 1
        self._counts[user_id] = count

        # 判断是否需要检查
        if count == self.FIRST_CHECK:
            return self.CHECK_PROMPT
        elif count > self.FIRST_CHECK and (count - self.FIRST_CHECK) % self.REPEAT_CHECK == 0:
            return self.CHECK_PROMPT
        return None

    def reset(self, user_id: str) -> None:
        """重置用户交互计数"""
        self._counts.pop(user_id, None)

    def get_count(self, user_id: str) -> int:
        """获取用户当前交互次数"""
        return self._counts.get(user_id, 0)


class ContextManager:
    """统一上下文管理器

    同时服务主 Agent 模式和 Kimi 直连模式。
    """

    def __init__(
        self,
        max_tokens: int | None = None,
        warning_threshold: float | None = None,
        kimi_first_check: int | None = None,
        kimi_repeat_check: int | None = None,
        catalog: PromptCatalog | None = None,
    ):
        self.agent_monitor = AgentContextMonitor(max_tokens, warning_threshold, catalog)
        self.kimi_tracker = KimiModeTracker(catalog)
        if kimi_first_check is not None:
            self.kimi_tracker.FIRST_CHECK = kimi_first_check
        if kimi_repeat_check is not None:
            self.kimi_tracker.REPEAT_CHECK = kimi_repeat_check

    def check_agent(self, memory: ConversationMemory) -> ContextStatus:
        """检查主 Agent 上下文"""
        return self.agent_monitor.check(memory)

    def get_agent_warning(self, status: ContextStatus) -> str:
        """获取主 Agent 预警消息"""
        return self.agent_monitor.get_warning_message(status)

    async def compact_agent(self, memory: ConversationMemory, llm_client) -> str:
        """压缩主 Agent 对话记忆"""
        return await self.agent_monitor.compact(memory, llm_client)

    def clear_agent(self, memory: ConversationMemory) -> None:
        """清空主 Agent 对话记忆"""
        self.agent_monitor.clear(memory)

    def track_kimi(self, user_id: str) -> str | None:
        """记录 Kimi 模式交互，返回检查提示"""
        return self.kimi_tracker.track(user_id)

    def reset_kimi(self, user_id: str) -> None:
        """重置 Kimi 模式交互计数"""
        self.kimi_tracker.reset(user_id)
