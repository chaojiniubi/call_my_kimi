"""执行器模块

提供 Executor 用于编排 AI 代码助手执行用户命令，
收集执行结果和 Git diff，并格式化为 OutgoingMessage。
"""

from pathlib import Path

from src.config import Settings
from src.core.git import GitOperator
from src.core.formatter import MessageFormatter
from src.adapters.base import CodeAssistantAdapter
from src.models.message import Command, OutgoingMessage


class Executor:
    """命令执行器

    职责：
    - 将 Command 转换为实际工作路径
    - 调用 AI 适配器执行代码任务
    - 收集 Git diff 并格式化输出
    - 返回 OutgoingMessage
    """

    def __init__(self, cfg: Settings, ai: CodeAssistantAdapter, git: GitOperator | None = None):
        """
        Args:
            cfg: 全局配置，包含工作目录、行为参数等。
            ai: 代码助手适配器，负责实际执行代码任务。
            git: 可选的外部 GitOperator 实例；未提供时内部创建新实例。
        """
        self.cfg = cfg
        self.ai = ai
        self.git = git if git is not None else GitOperator()
        self.formatter = MessageFormatter(cfg.behavior.max_output_length)

    async def run(self, cmd: Command) -> OutgoingMessage:
        """执行用户命令并返回格式化消息

        Args:
            cmd: 用户命令，包含 project、task、user_id。

        Returns:
            OutgoingMessage: 发送给用户的消息。
        """
        path = Path(self.cfg.security.workspace) / cmd.project
        if not path.exists() or not path.is_dir():
            return OutgoingMessage(
                user_id=cmd.user_id,
                text=f"项目未找到：{cmd.project}，请检查项目名是否正确。",
            )
        result = await self.ai.execute(
            str(path), cmd.task, self.cfg.tools["kimi_code"].default_timeout
        )
        try:
            diff = await self.git.diff(path)
        except Exception as e:
            diff = f"[git diff 失败: {e}]"
        text = self.formatter.format(result, diff)
        return OutgoingMessage(user_id=cmd.user_id, text=text)
