"""消息格式化模块

提供 MessageFormatter 用于将执行结果和 diff 格式化为用户可读消息。
"""

from src.i18n import load_catalog
from src.i18n.catalog import PromptCatalog


class MessageFormatter:
    """消息格式化器

    将 ExecutionResult 和 diff 拼接为带前缀的格式化字符串，
    支持最大长度截断。
    """

    def __init__(self, max_length: int = 2000, catalog: PromptCatalog | None = None):
        """
        Args:
            max_length: 输出消息最大长度，默认 2000。
            catalog: 多语言提示词目录，默认加载中文。
        """
        self.max_length = max_length
        self.catalog = catalog or load_catalog("zh")

    def format(self, result, diff: str = "") -> str:
        """格式化执行结果为字符串

        Args:
            result: ExecutionResult 对象，包含 stdout、stderr、exit_code。
            diff: 可选的 git diff 字符串。

        Returns:
            格式化后的消息字符串，带 "Kimi Code：" 前缀。
        """
        parts = [self.catalog.get("formatter.prefix")]

        if result.exit_code != 0:
            parts.append(self.catalog.get("formatter.execution_failed", exit_code=result.exit_code))
        else:
            parts.append(self.catalog.get("formatter.execution_success"))

        if result.stdout:
            parts.append(f"\n{self.catalog.get('formatter.stdout_label')}\n{result.stdout}")

        if result.stderr:
            parts.append(f"\n{self.catalog.get('formatter.stderr_label')}\n{result.stderr}")

        if diff:
            parts.append(f"\n{self.catalog.get('formatter.diff_label')}\n{diff}")
        elif result.diff:
            parts.append(f"\n{self.catalog.get('formatter.diff_label')}\n{result.diff}")

        text = "".join(parts)

        if len(text) > self.max_length:
            text = text[: self.max_length - 3] + "..."

        return text
