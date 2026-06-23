"""命令解析器模块

提供从自然语言文本中解析项目名和任务描述的能力。
支持多种中文句式变体。
"""

import re

from src.models.message import Command


class CommandParser:
    """命令解析器

    使用正则表达式匹配多种常见的中文命令句式，
    提取项目名和任务描述，返回 Command 对象。
    """

    PATTERNS = [
        # 句式1: "帮我把 <项目> 的 <任务>" / "帮我改一下 <项目> 的 <任务>"
        re.compile(r"(?:帮我把?|帮我改一下|帮我处理一下|帮我看看|处理|打开|修改|优化)\s*(?:一下)?\s*(\S+)\s*(?:的|项目?里?)?\s*[，,]?\s*(.+)", re.S),
        # 句式2: "在 <项目> 里 <任务>"
        re.compile(r"在\s*(\S+)\s*(?:项目?)?\s*里\s*[，,]?\s*(.+)", re.S),
        # 句式3: "<项目>：<任务>" / "<项目>: <任务>"
        re.compile(r"(\S+)\s*[：:]\s*(.+)", re.S),
    ]

    # 非法字符：路径分隔符和父目录引用
    _INVALID_PROJECT_PATTERN = re.compile(r"[\./\\]|\.\.")

    def parse(self, text: str, user_id: str) -> Command | None:
        """解析文本为 Command

        Args:
            text: 用户输入的自然语言文本
            user_id: 用户标识

        Returns:
            解析成功返回 Command，失败返回 None
        """
        for pat in self.PATTERNS:
            m = pat.search(text)
            if m:
                project = m.group(1).strip()
                if self._INVALID_PROJECT_PATTERN.search(project):
                    return None
                return Command(
                    project=project,
                    task=m.group(2).strip(),
                    user_id=user_id,
                )
        return None
