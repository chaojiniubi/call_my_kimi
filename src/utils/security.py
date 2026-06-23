"""安全工具模块

提供路径和命令的安全校验，限制 Agent 只能在 workspace 内操作。
"""

from pathlib import Path


class SecurityError(Exception):
    """安全校验失败异常"""

    pass


def resolve_workspace_path(workspace: str, relative_path: str) -> Path:
    """将相对路径解析为 workspace 内的绝对路径

    拒绝任何试图跳出 workspace 的路径（如 ../、符号链接等）。

    Args:
        workspace: workspace 根目录
        relative_path: 用户或 LLM 提供的相对路径

    Returns:
        Path: 解析后的绝对路径

    Raises:
        SecurityError: 路径试图逃逸 workspace 或包含非法字符
    """
    base = Path(workspace).resolve()
    # 先拒绝明显非法的字符
    if ".." in Path(relative_path).parts:
        raise SecurityError(f"路径不允许包含 ..: {relative_path}")

    target = (base / relative_path).resolve()
    # 再次确认 target 在 base 之下
    try:
        target.relative_to(base)
    except ValueError as exc:
        raise SecurityError(f"路径超出 workspace 范围: {relative_path}") from exc

    return target


def is_safe_path(workspace: str, relative_path: str) -> bool:
    """判断路径是否安全"""
    try:
        resolve_workspace_path(workspace, relative_path)
        return True
    except SecurityError:
        return False
