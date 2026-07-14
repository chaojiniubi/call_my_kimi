"""多语言提示词目录入口

支持从 `src/i18n/prompts/<language>.md` 加载对应语言的提示词。
"""

from __future__ import annotations

from pathlib import Path

from loguru import logger

from src.i18n.catalog import PromptCatalog


DEFAULT_LANGUAGE = "zh"


def _prompts_dir() -> Path:
    """提示词文件所在目录"""
    return Path(__file__).parent / "prompts"


def load_catalog(language: str) -> PromptCatalog:
    """加载指定语言的提示词目录

    若对应语言文件不存在，则回退到默认语言（中文）。
    """
    prompts_dir = _prompts_dir()
    path = prompts_dir / f"{language}.md"

    if not path.exists():
        logger.warning(
            f"Language file not found: {path}, falling back to {DEFAULT_LANGUAGE}"
        )
        path = prompts_dir / f"{DEFAULT_LANGUAGE}.md"

    try:
        return PromptCatalog.from_file(path)
    except Exception:
        logger.exception(f"Failed to load prompt catalog: {path}")
        fallback = prompts_dir / f"{DEFAULT_LANGUAGE}.md"
        if path == fallback:
            raise
        return PromptCatalog.from_file(fallback)
