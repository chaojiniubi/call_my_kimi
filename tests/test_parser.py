"""命令解析器测试

测试 CommandParser 的解析逻辑，包括：
- 成功解析项目名和任务描述
- 解析失败时返回 None
- 不同句式变体的兼容性
"""

import pytest

from src.core.parser import CommandParser


def test_parse_project_and_task():
    """测试基本解析：项目名 + 任务描述"""
    p = CommandParser()
    cmd = p.parse("帮我把 call_my_kimi 的 README 写完整", "ou_1")
    assert cmd is not None
    assert cmd.project == "call_my_kimi"
    assert "README" in cmd.task
    assert cmd.user_id == "ou_1"


def test_parse_failure():
    """测试无法匹配的文本返回 None"""
    assert CommandParser().parse("hello", "ou_1") is None


def test_parse_with_colon_separator():
    """测试使用冒号分隔的格式"""
    p = CommandParser()
    cmd = p.parse("my_project: 修复登录bug", "ou_2")
    assert cmd is not None
    assert cmd.project == "my_project"
    assert "修复登录bug" in cmd.task


def test_parse_strip_whitespace():
    """测试解析结果自动去除首尾空白"""
    p = CommandParser()
    cmd = p.parse("  project_name  :   做一些事情  ", "ou_3")
    assert cmd is not None
    assert cmd.project == "project_name"
    assert cmd.task == "做一些事情"


def test_parse_rejects_path_traversal():
    """测试包含 .. 或路径分隔符的项目名被拒绝"""
    p = CommandParser()
    assert p.parse("帮我把 ../etc 的 读取文件", "ou_1") is None
    assert p.parse("帮我把 foo/bar 的 读取文件", "ou_1") is None
    assert p.parse("帮我把 foo\\bar 的 读取文件", "ou_1") is None
    assert p.parse("帮我把 .hidden 的 读取文件", "ou_1") is None
    assert p.parse("处理 正常项目，读取文件", "ou_1") is not None
