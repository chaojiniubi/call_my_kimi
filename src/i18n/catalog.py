"""多语言提示词目录

按语言维护 Markdown 文件，每个文件内用 `# key` 分节，
相同 key 在不同语言文件中保持对齐，方便扩展新语言。
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from loguru import logger


class PromptCatalog:
    """提示词目录

    从 Markdown 文件加载文本资源，支持字符串、字符串列表和占位符渲染。
    """

    _SECTION_RE = re.compile(r"^#\s+(.+?)\s*$", re.MULTILINE)

    def __init__(self, data: dict[str, Any]):
        self._data = data

    @classmethod
    def from_file(cls, path: Path) -> "PromptCatalog":
        """从 Markdown 文件加载目录"""
        text = path.read_text(encoding="utf-8")
        return cls.from_text(text)

    @classmethod
    def from_text(cls, text: str) -> "PromptCatalog":
        """从 Markdown 文本加载目录"""
        data: dict[str, Any] = {}
        matches = list(cls._SECTION_RE.finditer(text))

        for i, match in enumerate(matches):
            key = match.group(1).strip()
            start = match.end()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
            body = text[start:end].strip("\n")
            data[key] = cls._parse_body(body)

        return cls(data)

    @staticmethod
    def _parse_body(body: str) -> str | list[str]:
        """解析章节体

        若所有非空行都以 `- ` 开头，则解析为字符串列表；否则保留原字符串。
        """
        lines = body.splitlines()
        non_empty = [line for line in lines if line.strip()]
        if non_empty and all(line.strip().startswith("- ") for line in non_empty):
            return [line.strip()[2:].strip() for line in non_empty]
        return body

    def get(self, key: str, default: str | None = None, **kwargs) -> str:
        """获取字符串值，支持 `{placeholder}` 渲染"""
        value = self._data.get(key, default)
        if value is None:
            logger.warning(f"Missing i18n key: {key}")
            return f"[{key}]"
        if not isinstance(value, str):
            logger.warning(f"i18n key {key} is not a string, got {type(value).__name__}")
            return str(value)
        if kwargs:
            try:
                return value.format(**kwargs)
            except KeyError as exc:
                logger.warning(f"Missing placeholder {exc} for i18n key {key}")
                return value
        return value

    def get_list(self, key: str, default: list[str] | None = None) -> list[str]:
        """获取字符串列表值"""
        value = self._data.get(key, default)
        if value is None:
            logger.warning(f"Missing i18n list key: {key}")
            return []
        if isinstance(value, str):
            return [line.strip() for line in value.splitlines() if line.strip()]
        if isinstance(value, list):
            return [str(item) for item in value]
        logger.warning(f"i18n key {key} is not a list, got {type(value).__name__}")
        return []

    def get_raw(self, key: str, default: Any = None) -> Any:
        """获取原始值（用于正则表达式等需要保持原样的场景）"""
        return self._data.get(key, default)
