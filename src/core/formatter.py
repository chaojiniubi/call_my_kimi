"""消息格式化模块

提供 MessageFormatter 用于将执行结果和 diff 格式化为用户可读消息。
"""


class MessageFormatter:
    """消息格式化器

    将 ExecutionResult 和 diff 拼接为带前缀的格式化字符串，
    支持最大长度截断。
    """

    def __init__(self, max_length: int = 2000):
        """
        Args:
            max_length: 输出消息最大长度，默认 2000。
        """
        self.max_length = max_length

    def format(self, result, diff: str = "") -> str:
        """格式化执行结果为字符串

        Args:
            result: ExecutionResult 对象，包含 stdout、stderr、exit_code。
            diff: 可选的 git diff 字符串。

        Returns:
            格式化后的消息字符串，带 "Kimi Code：" 前缀。
        """
        parts = ["Kimi Code："]

        if result.exit_code != 0:
            parts.append(f"执行失败（exit_code={result.exit_code}）")
        else:
            parts.append("执行成功")

        if result.stdout:
            parts.append(f"\n标准输出：\n{result.stdout}")

        if result.stderr:
            parts.append(f"\n标准错误：\n{result.stderr}")

        if diff:
            parts.append(f"\n代码变更：\n{diff}")
        elif result.diff:
            parts.append(f"\n代码变更：\n{result.diff}")

        text = "".join(parts)

        if len(text) > self.max_length:
            text = text[: self.max_length - 3] + "..."

        return text
