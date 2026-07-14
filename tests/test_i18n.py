"""i18n 提示词目录单元测试"""

import pytest

from src.i18n import load_catalog
from src.i18n.catalog import PromptCatalog


SAMPLE_MD = """
# simple.hello

Hello, {name}!

# simple.items

- one
- two
- three

# simple.empty

# simple.multiline

Line one.
Line two.
"""


@pytest.fixture
def catalog():
    return PromptCatalog.from_text(SAMPLE_MD)


def test_get_string_with_placeholder(catalog):
    assert catalog.get("simple.hello", name="World") == "Hello, World!"


def test_get_string_without_kwargs(catalog):
    assert catalog.get("simple.hello") == "Hello, {name}!"


def test_get_list(catalog):
    assert catalog.get_list("simple.items") == ["one", "two", "three"]


def test_get_missing_key_returns_key(catalog):
    assert catalog.get("missing.key") == "[missing.key]"


def test_get_list_missing_key_returns_empty(catalog):
    assert catalog.get_list("missing.key") == []


def test_multiline_string_preserved(catalog):
    assert catalog.get("simple.multiline") == "Line one.\nLine two."


def test_empty_body_returns_empty_string(catalog):
    assert catalog.get("simple.empty") == ""


def test_load_zh_catalog():
    catalog = load_catalog("zh")
    assert "你是 Call My Kimi" in catalog.get("system_prompt.default")
    assert "退出kimi code" in catalog.get_list("commands.kimi.force_exit_patterns")


def test_load_en_catalog():
    catalog = load_catalog("en")
    assert "Call My Kimi" in catalog.get("system_prompt.default")
    assert "exit kimi code" in catalog.get_list("commands.kimi.force_exit_patterns")


def test_load_unknown_language_falls_back_to_zh():
    catalog = load_catalog("fr")
    assert "你是 Call My Kimi" in catalog.get("system_prompt.default")


def test_zh_and_en_have_same_keys():
    """两种语言的提示词文件包含相同的 key 集合"""
    zh = load_catalog("zh")
    en = load_catalog("en")
    assert set(zh._data.keys()) == set(en._data.keys())
