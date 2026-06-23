"""执行代码任务工具"""

from pathlib import Path

from src.agent.tool import Tool, ToolParameter
from src.core.executor import Executor
from src.core.state import StateManager
from src.models.message import Command


class ExecuteTaskTool(Tool):
    """在 workspace 指定项目中执行代码修改任务"""

    def __init__(self, executor: Executor, state: StateManager, workspace: str):
        self.executor = executor
        self.state = state
        self.workspace = Path(workspace)

    @property
    def name(self) -> str:
        return "execute_task"

    @property
    def description(self) -> str:
        return (
            "在 workspace 下的指定项目中执行代码修改任务，调用 Kimi Code CLI。"
            "执行前请确保项目存在，必要时可先调用 list_projects 查看。"
        )

    @property
    def parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="project",
                param_type="string",
                description="项目名称，对应 workspace 下的目录名",
            ),
            ToolParameter(
                name="task",
                param_type="string",
                description="具体的代码修改任务描述",
            ),
        ]

    async def execute(self, user_id: str, **kwargs) -> str:
        """执行代码任务"""
        project = kwargs.get("project", "").strip()
        task = kwargs.get("task", "").strip()
        if not project or not task:
            return "请提供项目名和任务描述。"

        path = self.workspace / project
        if not path.exists() or not path.is_dir():
            return f"项目未找到：{project}，请先用 list_projects 查看可用项目。"

        cmd = Command(project=project, task=task, user_id=user_id)
        result = await self.executor.run(cmd)
        self.state.set_last_project(user_id, str(path))
        return result.text
