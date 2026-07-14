"""命令解析器模块

提供从自然语言文本中解析项目名和任务描述的能力。
支持多种语言句式变体，具体模式从 i18n catalog 读取。
"""

import re

from src.i18n import load_catalog
from src.i18n.catalog import PromptCatalog
from src.models.message import Command


class CommandParser:
    """命令解析器

    使用正则表达式匹配多种常见的命令句式，
    提取项目名和任务描述，返回 Command 对象。
    """

    # 非法字符：路径分隔符和父目录引用
    _INVALID_PROJECT_PATTERN = re.compile(r"[\./\\]|\.\.")

    def __init__(self, catalog: PromptCatalog | None = None):
        self.catalog = catalog or load_catalog("zh")
        self.patterns: list[re.Pattern] = []
        for pattern in self.catalog.get_list("parser.patterns"):
            self.patterns.append(re.compile(pattern, re.S))

    def parse(self, text: str, user_id: str) -> Command | None:
        """解析文本为 Command

        Args:
            text: 用户输入的自然语言文本
            user_id: 用户标识

        Returns:
            解析成功返回 Command，失败返回 None
        """
        for pat in self.patterns:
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
