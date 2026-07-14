"""执行代码任务工具"""

from pathlib import Path

from src.agent.tool import Tool, ToolParameter
from src.core.executor import Executor
from src.core.state import StateManager
from src.i18n import load_catalog
from src.i18n.catalog import PromptCatalog
from src.models.message import Command


class ExecuteTaskTool(Tool):
    """在 workspace 指定项目中执行代码修改任务"""

    def __init__(
        self,
        executor: Executor,
        state: StateManager,
        workspace: str,
        catalog: PromptCatalog | None = None,
    ):
        self.executor = executor
        self.state = state
        self.workspace = Path(workspace)
        self.catalog = catalog or load_catalog("zh")

    @property
    def name(self) -> str:
        return "execute_task"

    @property
    def description(self) -> str:
        return self.catalog.get("tools.execute_task.description")

    @property
    def parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="project",
                param_type="string",
                description=self.catalog.get("tools.execute_task.params.project"),
            ),
            ToolParameter(
                name="task",
                param_type="string",
                description=self.catalog.get("tools.execute_task.params.task"),
            ),
        ]

    async def execute(self, user_id: str, **kwargs) -> str:
        """执行代码任务"""
        project = kwargs.get("project", "").strip()
        task = kwargs.get("task", "").strip()
        if not project or not task:
            return self.catalog.get("tools.execute_task.missing_args")

        path = self.workspace / project
        if not path.exists() or not path.is_dir():
            return self.catalog.get(
                "tools.execute_task.project_not_found",
                project=project,
            )

        cmd = Command(project=project, task=task, user_id=user_id)
        result = await self.executor.run(cmd)
        self.state.set_last_project(user_id, str(path))
        return result.text
