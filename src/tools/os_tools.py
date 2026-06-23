"""操作系统工具包

提供 Agent 可用的文件系统与命令执行工具，所有操作限制在 workspace 内。
"""

import asyncio
import fnmatch
import shutil
from pathlib import Path

from src.agent.tool import Tool, ToolParameter
from src.utils.security import SecurityError, resolve_workspace_path


class FileReadTool(Tool):
    """读取 workspace 内文件内容"""

    def __init__(self, workspace: str):
        self.workspace = workspace

    @property
    def name(self) -> str:
        return "file_read"

    @property
    def description(self) -> str:
        return "读取 workspace 内指定文件的文本内容"

    @property
    def parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="path",
                param_type="string",
                description="相对于 workspace 的文件路径",
            ),
        ]

    async def execute(self, user_id: str, **kwargs) -> str:
        path = kwargs.get("path", "")
        try:
            target = resolve_workspace_path(self.workspace, path)
        except SecurityError as exc:
            return f"路径不安全：{exc}"
        if not target.exists():
            return f"文件不存在：{path}"
        if target.is_dir():
            return f"{path} 是目录，请用 list_directory 查看。"
        try:
            return target.read_text(encoding="utf-8", errors="replace")
        except Exception as exc:
            return f"读取失败：{exc}"


class FileWriteTool(Tool):
    """写入 workspace 内文件（危险操作）"""

    def __init__(self, workspace: str):
        self.workspace = workspace

    @property
    def name(self) -> str:
        return "file_write"

    @property
    def description(self) -> str:
        return "向 workspace 内指定文件写入内容，会覆盖原有内容。这是一个写操作。"

    @property
    def parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="path",
                param_type="string",
                description="相对于 workspace 的文件路径",
            ),
            ToolParameter(
                name="content",
                param_type="string",
                description="要写入的文本内容",
            ),
        ]

    @property
    def is_dangerous(self) -> bool:
        return True

    async def execute(self, user_id: str, **kwargs) -> str:
        path = kwargs.get("path", "")
        content = kwargs.get("content", "")
        try:
            target = resolve_workspace_path(self.workspace, path)
        except SecurityError as exc:
            return f"路径不安全：{exc}"
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
            return f"已写入：{path}"
        except Exception as exc:
            return f"写入失败：{exc}"


class FileDeleteTool(Tool):
    """删除 workspace 内文件或目录（危险操作）"""

    def __init__(self, workspace: str):
        self.workspace = workspace

    @property
    def name(self) -> str:
        return "file_delete"

    @property
    def description(self) -> str:
        return "删除 workspace 内指定的文件或空目录。这是一个危险操作。"

    @property
    def parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="path",
                param_type="string",
                description="相对于 workspace 的文件或目录路径",
            ),
        ]

    @property
    def is_dangerous(self) -> bool:
        return True

    async def execute(self, user_id: str, **kwargs) -> str:
        path = kwargs.get("path", "")
        try:
            target = resolve_workspace_path(self.workspace, path)
        except SecurityError as exc:
            return f"路径不安全：{exc}"
        if not target.exists():
            return f"不存在：{path}"
        try:
            if target.is_dir():
                target.rmdir()
                return f"已删除空目录：{path}"
            target.unlink()
            return f"已删除文件：{path}"
        except Exception as exc:
            return f"删除失败：{exc}"


class DirectoryCreateTool(Tool):
    """在 workspace 内创建目录"""

    def __init__(self, workspace: str):
        self.workspace = workspace

    @property
    def name(self) -> str:
        return "directory_create"

    @property
    def description(self) -> str:
        return "在 workspace 内创建目录（递归创建父目录）"

    @property
    def parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="path",
                param_type="string",
                description="相对于 workspace 的目录路径",
            ),
        ]

    async def execute(self, user_id: str, **kwargs) -> str:
        path = kwargs.get("path", "")
        try:
            target = resolve_workspace_path(self.workspace, path)
        except SecurityError as exc:
            return f"路径不安全：{exc}"
        try:
            target.mkdir(parents=True, exist_ok=True)
            return f"已创建目录：{path}"
        except Exception as exc:
            return f"创建失败：{exc}"


class DirectoryDeleteTool(Tool):
    """删除 workspace 内目录及其内容（危险操作）"""

    def __init__(self, workspace: str):
        self.workspace = workspace

    @property
    def name(self) -> str:
        return "directory_delete"

    @property
    def description(self) -> str:
        return "删除 workspace 内指定的目录及其所有内容。这是一个危险操作。"

    @property
    def parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="path",
                param_type="string",
                description="相对于 workspace 的目录路径",
            ),
        ]

    @property
    def is_dangerous(self) -> bool:
        return True

    async def execute(self, user_id: str, **kwargs) -> str:
        path = kwargs.get("path", "")
        try:
            target = resolve_workspace_path(self.workspace, path)
        except SecurityError as exc:
            return f"路径不安全：{exc}"
        if not target.exists():
            return f"目录不存在：{path}"
        if not target.is_dir():
            return f"{path} 不是目录"
        try:
            shutil.rmtree(target)
            return f"已删除目录及其内容：{path}"
        except Exception as exc:
            return f"删除失败：{exc}"


class ListDirectoryTool(Tool):
    """列出 workspace 内目录内容"""

    def __init__(self, workspace: str):
        self.workspace = workspace

    @property
    def name(self) -> str:
        return "list_directory"

    @property
    def description(self) -> str:
        return "列出 workspace 内指定目录下的文件和子目录"

    @property
    def parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="path",
                param_type="string",
                description="相对于 workspace 的目录路径，可选，默认 workspace 根目录",
                required=False,
            ),
        ]

    async def execute(self, user_id: str, **kwargs) -> str:
        relative = kwargs.get("path") or "."
        try:
            target = resolve_workspace_path(self.workspace, relative)
        except SecurityError as exc:
            return f"路径不安全：{exc}"
        if not target.exists():
            return f"目录不存在：{relative}"
        if not target.is_dir():
            return f"{relative} 不是目录"
        try:
            items = sorted(target.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
            lines = []
            for item in items:
                marker = "📁" if item.is_dir() else "📄"
                lines.append(f"{marker} {item.name}")
            return "\n".join(lines) if lines else "目录为空"
        except Exception as exc:
            return f"列出目录失败：{exc}"


class GrepFilesTool(Tool):
    """在 workspace 内搜索文件内容"""

    def __init__(self, workspace: str):
        self.workspace = workspace

    @property
    def name(self) -> str:
        return "grep_files"

    @property
    def description(self) -> str:
        return "在 workspace 内搜索包含指定关键词的文件，支持 glob 模式过滤文件名"

    @property
    def parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="keyword",
                param_type="string",
                description="要搜索的关键词",
            ),
            ToolParameter(
                name="path",
                param_type="string",
                description="相对于 workspace 的搜索目录，可选，默认 workspace 根目录",
                required=False,
            ),
            ToolParameter(
                name="glob",
                param_type="string",
                description="文件过滤模式，例如 *.py、*.md，可选",
                required=False,
            ),
        ]

    async def execute(self, user_id: str, **kwargs) -> str:
        keyword = kwargs.get("keyword", "")
        relative = kwargs.get("path") or "."
        glob_pattern = kwargs.get("glob") or "*"
        if not keyword:
            return "请提供关键词。"
        try:
            target = resolve_workspace_path(self.workspace, relative)
        except SecurityError as exc:
            return f"路径不安全：{exc}"
        if not target.is_dir():
            return f"{relative} 不是目录"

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
            return f"搜索失败：{exc}"

        if not matches:
            return f"未找到包含「{keyword}」的内容。"
        return "\n".join(matches[:20])


class RunCommandTool(Tool):
    """在 workspace 内运行受限命令（危险操作）"""

    # 允许执行的命令白名单
    ALLOWED_COMMANDS = {"dir", "echo", "type", "findstr", "git", "python"}

    def __init__(self, workspace: str):
        self.workspace = workspace

    @property
    def name(self) -> str:
        return "run_command"

    @property
    def description(self) -> str:
        return (
            "在 workspace 内运行受限的系统命令。"
            "只允许以下命令：dir、echo、type、findstr、git、python。"
            "这是一个危险操作。"
        )

    @property
    def parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="command",
                param_type="string",
                description="要执行的命令字符串（仅允许白名单内的命令）",
            ),
        ]

    @property
    def is_dangerous(self) -> bool:
        return True

    async def execute(self, user_id: str, **kwargs) -> str:
        command = kwargs.get("command", "").strip()
        if not command:
            return "请提供命令。"

        first_token = command.split()[0].lower()
        if first_token not in self.ALLOWED_COMMANDS:
            return f"不允许执行命令：{first_token}。仅允许：{', '.join(sorted(self.ALLOWED_COMMANDS))}"

        try:
            proc = await asyncio.create_subprocess_shell(
                command,
                cwd=self.workspace,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=30)
            output = stdout.decode(errors="replace")
            err = stderr.decode(errors="replace")
            if proc.returncode != 0:
                return f"命令退出码 {proc.returncode}：\n{err or output}"
            return output or err or "命令执行完成，无输出。"
        except asyncio.TimeoutError:
            return "命令执行超时（30 秒）"
        except Exception as exc:
            return f"命令执行失败：{exc}"
