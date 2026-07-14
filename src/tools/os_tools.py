"""操作系统工具包

提供 Agent 可用的文件系统与命令执行工具，所有操作限制在 workspace 内。
"""

import asyncio
import fnmatch
import shutil
from pathlib import Path

from src.agent.tool import Tool, ToolParameter
from src.i18n import load_catalog
from src.i18n.catalog import PromptCatalog
from src.utils.security import SecurityError, resolve_workspace_path


class FileReadTool(Tool):
    """读取 workspace 内文件内容"""

    def __init__(self, workspace: str, catalog: PromptCatalog | None = None):
        self.workspace = workspace
        self.catalog = catalog or load_catalog("zh")

    @property
    def name(self) -> str:
        return "file_read"

    @property
    def description(self) -> str:
        return self.catalog.get("tools.file_read.description")

    @property
    def parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="path",
                param_type="string",
                description=self.catalog.get("tools.file_read.params.path"),
            ),
        ]

    async def execute(self, user_id: str, **kwargs) -> str:
        path = kwargs.get("path", "")
        try:
            target = resolve_workspace_path(self.workspace, path)
        except SecurityError as exc:
            return self.catalog.get("tools.file_read.path_unsafe", exc=exc)
        if not target.exists():
            return self.catalog.get("tools.file_read.not_found", path=path)
        if target.is_dir():
            return self.catalog.get("tools.file_read.is_directory", path=path)
        try:
            return target.read_text(encoding="utf-8", errors="replace")
        except Exception as exc:
            return self.catalog.get("tools.file_read.failed", exc=exc)


class FileWriteTool(Tool):
    """写入 workspace 内文件（危险操作）"""

    def __init__(self, workspace: str, catalog: PromptCatalog | None = None):
        self.workspace = workspace
        self.catalog = catalog or load_catalog("zh")

    @property
    def name(self) -> str:
        return "file_write"

    @property
    def description(self) -> str:
        return self.catalog.get("tools.file_write.description")

    @property
    def parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="path",
                param_type="string",
                description=self.catalog.get("tools.file_write.params.path"),
            ),
            ToolParameter(
                name="content",
                param_type="string",
                description=self.catalog.get("tools.file_write.params.content"),
            ),
        ]

    @property
    def is_dangerous(self) -> bool:
        return True

    @property
    def dangerous_description(self) -> str:
        return self.catalog.get("tools.file_write.is_dangerous_hint", path="{path}")

    async def execute(self, user_id: str, **kwargs) -> str:
        path = kwargs.get("path", "")
        content = kwargs.get("content", "")
        try:
            target = resolve_workspace_path(self.workspace, path)
        except SecurityError as exc:
            return self.catalog.get("tools.file_write.path_unsafe", exc=exc)
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
            return self.catalog.get("tools.file_write.success", path=path)
        except Exception as exc:
            return self.catalog.get("tools.file_write.failed", exc=exc)


class FileDeleteTool(Tool):
    """删除 workspace 内文件或目录（危险操作）"""

    def __init__(self, workspace: str, catalog: PromptCatalog | None = None):
        self.workspace = workspace
        self.catalog = catalog or load_catalog("zh")

    @property
    def name(self) -> str:
        return "file_delete"

    @property
    def description(self) -> str:
        return self.catalog.get("tools.file_delete.description")

    @property
    def parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="path",
                param_type="string",
                description=self.catalog.get("tools.file_delete.params.path"),
            ),
        ]

    @property
    def is_dangerous(self) -> bool:
        return True

    @property
    def dangerous_description(self) -> str:
        return self.catalog.get("tools.file_delete.is_dangerous_hint", path="{path}")

    async def execute(self, user_id: str, **kwargs) -> str:
        path = kwargs.get("path", "")
        try:
            target = resolve_workspace_path(self.workspace, path)
        except SecurityError as exc:
            return self.catalog.get("tools.file_delete.path_unsafe", exc=exc)
        if not target.exists():
            return self.catalog.get("tools.file_delete.not_found", path=path)
        try:
            if target.is_dir():
                target.rmdir()
                return self.catalog.get("tools.file_delete.empty_dir_deleted", path=path)
            target.unlink()
            return self.catalog.get("tools.file_delete.file_deleted", path=path)
        except Exception as exc:
            return self.catalog.get("tools.file_delete.failed", exc=exc)


class DirectoryCreateTool(Tool):
    """在 workspace 内创建目录"""

    def __init__(self, workspace: str, catalog: PromptCatalog | None = None):
        self.workspace = workspace
        self.catalog = catalog or load_catalog("zh")

    @property
    def name(self) -> str:
        return "directory_create"

    @property
    def description(self) -> str:
        return self.catalog.get("tools.directory_create.description")

    @property
    def parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="path",
                param_type="string",
                description=self.catalog.get("tools.directory_create.params.path"),
            ),
        ]

    async def execute(self, user_id: str, **kwargs) -> str:
        path = kwargs.get("path", "")
        try:
            target = resolve_workspace_path(self.workspace, path)
        except SecurityError as exc:
            return self.catalog.get("tools.directory_create.path_unsafe", exc=exc)
        try:
            target.mkdir(parents=True, exist_ok=True)
            return self.catalog.get("tools.directory_create.success", path=path)
        except Exception as exc:
            return self.catalog.get("tools.directory_create.failed", exc=exc)


class DirectoryDeleteTool(Tool):
    """删除 workspace 内目录及其内容（危险操作）"""

    def __init__(self, workspace: str, catalog: PromptCatalog | None = None):
        self.workspace = workspace
        self.catalog = catalog or load_catalog("zh")

    @property
    def name(self) -> str:
        return "directory_delete"

    @property
    def description(self) -> str:
        return self.catalog.get("tools.directory_delete.description")

    @property
    def parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="path",
                param_type="string",
                description=self.catalog.get("tools.directory_delete.params.path"),
            ),
        ]

    @property
    def is_dangerous(self) -> bool:
        return True

    @property
    def dangerous_description(self) -> str:
        return self.catalog.get("tools.directory_delete.is_dangerous_hint", path="{path}")

    async def execute(self, user_id: str, **kwargs) -> str:
        path = kwargs.get("path", "")
        try:
            target = resolve_workspace_path(self.workspace, path)
        except SecurityError as exc:
            return self.catalog.get("tools.directory_delete.path_unsafe", exc=exc)
        if not target.exists():
            return self.catalog.get("tools.directory_delete.not_found", path=path)
        if not target.is_dir():
            return self.catalog.get("tools.directory_delete.not_directory", path=path)
        try:
            shutil.rmtree(target)
            return self.catalog.get("tools.directory_delete.success", path=path)
        except Exception as exc:
            return self.catalog.get("tools.directory_delete.failed", exc=exc)


class ListDirectoryTool(Tool):
    """列出 workspace 内目录内容"""

    def __init__(self, workspace: str, catalog: PromptCatalog | None = None):
        self.workspace = workspace
        self.catalog = catalog or load_catalog("zh")

    @property
    def name(self) -> str:
        return "list_directory"

    @property
    def description(self) -> str:
        return self.catalog.get("tools.list_directory.description")

    @property
    def parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="path",
                param_type="string",
                description=self.catalog.get("tools.list_directory.params.path"),
                required=False,
            ),
        ]

    async def execute(self, user_id: str, **kwargs) -> str:
        relative = kwargs.get("path") or "."
        try:
            target = resolve_workspace_path(self.workspace, relative)
        except SecurityError as exc:
            return self.catalog.get("tools.list_directory.path_unsafe", exc=exc)
        if not target.exists():
            return self.catalog.get("tools.list_directory.not_found", path=relative)
        if not target.is_dir():
            return self.catalog.get("tools.list_directory.not_directory", path=relative)
        try:
            items = sorted(target.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
            lines = []
            for item in items:
                marker = "📁" if item.is_dir() else "📄"
                lines.append(f"{marker} {item.name}")
            if not lines:
                return self.catalog.get("tools.list_directory.empty", path=relative)
            prefix = self.catalog.get("tools.list_directory.prefix", path=relative)
            return prefix + "\n" + "\n".join(lines)
        except Exception as exc:
            return self.catalog.get("tools.list_directory.failed", exc=exc)


class GrepFilesTool(Tool):
    """在 workspace 内搜索文件内容"""

    def __init__(self, workspace: str, catalog: PromptCatalog | None = None):
        self.workspace = workspace
        self.catalog = catalog or load_catalog("zh")

    @property
    def name(self) -> str:
        return "grep_files"

    @property
    def description(self) -> str:
        return self.catalog.get("tools.grep_files.description")

    @property
    def parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="keyword",
                param_type="string",
                description=self.catalog.get("tools.grep_files.params.keyword"),
            ),
            ToolParameter(
                name="path",
                param_type="string",
                description=self.catalog.get("tools.grep_files.params.path"),
                required=False,
            ),
            ToolParameter(
                name="glob",
                param_type="string",
                description=self.catalog.get("tools.grep_files.params.glob"),
                required=False,
            ),
        ]

    async def execute(self, user_id: str, **kwargs) -> str:
        keyword = kwargs.get("keyword", "")
        relative = kwargs.get("path") or "."
        glob_pattern = kwargs.get("glob") or "*"
        if not keyword:
            return self.catalog.get("tools.grep_files.missing_keyword")
        try:
            target = resolve_workspace_path(self.workspace, relative)
        except SecurityError as exc:
            return self.catalog.get("tools.grep_files.path_unsafe", exc=exc)
        if not target.is_dir():
            return self.catalog.get("tools.grep_files.not_found", path=relative)

        matches: list[str] = []
        try:
            for file_path in target.rglob("*"):
                if not file_path.is_file():
                    continue
                if not fnmatch.fnmatch(file_path.name, glob_pattern):
                    continue
                try:
                    text = file_path.read_text(encoding="utf-8", errors="replace")
                except Exception:
                    continue
                for lineno, line in enumerate(text.splitlines(), 1):
                    if keyword in line:
                        rel = file_path.relative_to(Path(self.workspace).resolve())
                        matches.append(f"{rel}:{lineno}: {line.strip()}")
                        if len(matches) >= 20:
                            break
                if len(matches) >= 20:
                    break
        except Exception as exc:
            return self.catalog.get("tools.grep_files.failed", exc=exc)

        if not matches:
            return self.catalog.get("tools.grep_files.no_matches", keyword=keyword)
        return "\n".join(matches[:20])


class RunCommandTool(Tool):
    """在 workspace 内运行受限命令（危险操作）"""

    # 允许执行的命令白名单
    ALLOWED_COMMANDS = {"dir", "echo", "type", "findstr", "git", "python"}

    def __init__(self, workspace: str, catalog: PromptCatalog | None = None):
        self.workspace = workspace
        self.catalog = catalog or load_catalog("zh")

    @property
    def name(self) -> str:
        return "run_command"

    @property
    def description(self) -> str:
        allowed = ", ".join(sorted(self.ALLOWED_COMMANDS))
        return self.catalog.get("tools.run_command.description", allowed=allowed)

    @property
    def parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="command",
                param_type="string",
                description=self.catalog.get("tools.run_command.params.command"),
            ),
            ToolParameter(
                name="timeout",
                param_type="integer",
                description=self.catalog.get("tools.run_command.params.timeout"),
                required=False,
            ),
        ]

    @property
    def is_dangerous(self) -> bool:
        return True

    async def execute(self, user_id: str, **kwargs) -> str:
        command = kwargs.get("command", "").strip()
        timeout = kwargs.get("timeout") or 30
        if not command:
            return self.catalog.get("tools.run_command.missing_command")

        first_token = command.split()[0].lower()
        if first_token not in self.ALLOWED_COMMANDS:
            allowed = ", ".join(sorted(self.ALLOWED_COMMANDS))
            return self.catalog.get("tools.run_command.blocked", command=first_token, allowed=allowed)

        try:
            proc = await asyncio.create_subprocess_shell(
                command,
                cwd=self.workspace,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
            output = stdout.decode(errors="replace")
            err = stderr.decode(errors="replace")
            if proc.returncode != 0:
                return self.catalog.get(
                    "tools.run_command.result",
                    command=command,
                    exit_code=proc.returncode,
                    stdout=output,
                    stderr=err,
                )
            return output or err or self.catalog.get("tools.run_command.no_output")
        except asyncio.TimeoutError:
            return self.catalog.get("tools.run_command.timeout", timeout=timeout)
        except Exception as exc:
            return self.catalog.get("tools.run_command.failed", exc=exc)
