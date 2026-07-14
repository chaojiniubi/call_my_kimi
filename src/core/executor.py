"""执行器模块

提供 Executor 用于编排 AI 代码助手执行用户命令，
收集执行结果和 Git diff，并格式化为 OutgoingMessage。
"""

from pathlib import Path

from src.config import Settings
from src.core.formatter import MessageFormatter
from src.core.git import GitOperator
from src.i18n import load_catalog
from src.i18n.catalog import PromptCatalog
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

    def __init__(
        self,
        cfg: Settings,
        ai: CodeAssistantAdapter,
        git: GitOperator | None = None,
        catalog: PromptCatalog | None = None,
    ):
        """
        Args:
            cfg: 全局配置，包含工作目录、行为参数等。
            ai: 代码助手适配器，负责实际执行代码任务。
            git: 可选的外部 GitOperator 实例；未提供时内部创建新实例。
            catalog: 多语言提示词目录，默认根据 cfg.language 加载。
        """
        self.cfg = cfg
        self.ai = ai
        self.git = git if git is not None else GitOperator()
        self.catalog = catalog or load_catalog(cfg.language)
        self.formatter = MessageFormatter(cfg.behavior.max_output_length, self.catalog)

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
                text=self.catalog.get("executor.project_not_found", project=cmd.project),
            )
        result = await self.ai.execute(
            str(path),
            cmd.task,
            timeout=self.cfg.tools["kimi_code"].default_timeout,
        )
        try:
            diff = await self.git.diff(path)
        except Exception as e:
            diff = self.catalog.get("executor.git_diff_failed", exc=e)
        text = self.formatter.format(result, diff)
        return OutgoingMessage(user_id=cmd.user_id, text=text)
