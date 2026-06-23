"""Git 推送工具"""

from pathlib import Path

from src.agent.tool import Tool, ToolParameter
from src.core.git import GitOperator
from src.core.state import StateManager


class GitPushTool(Tool):
    """将项目推送到远程 git 仓库（危险操作）"""

    def __init__(self, git: GitOperator, state: StateManager, workspace: str):
        self.git = git
        self.state = state
        self.workspace = Path(workspace)

    @property
    def name(self) -> str:
        return "git_push"

    @property
    def description(self) -> str:
        return "将最近操作的项目推送到远程 git 仓库。这是一个危险操作，执行前需要用户确认。"

    @property
    def parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="project",
                param_type="string",
                description="可选，指定要推送的项目名。不填则推送最近操作的项目。",
                required=False,
            ),
        ]

    @property
    def is_dangerous(self) -> bool:
        return True

    async def execute(self, user_id: str, **kwargs) -> str:
        """执行 git push"""
        project = kwargs.get("project") or ""
        path = self._resolve_path(user_id, project)
        if path is None:
            return "未指定项目，也没有最近操作的项目。"
        if not path.exists():
            return f"项目未找到：{path.name}"
        rc, out, err = await self.git.push(path)
        if rc == 0:
            return f"推送成功：{out or '已完成'}"
        return f"推送失败：{err or out or '未知错误'}"

    def _resolve_path(self, user_id: str, project: str) -> Path | None:
        """解析项目路径"""
        if project:
            return self.workspace / project
        last = self.state.get_last_project(user_id)
        return Path(last) if last else None
