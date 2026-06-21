"""MessageFormatter 单元测试模块"""

from src.core.formatter import MessageFormatter
from src.models.message import ExecutionResult


def test_format_prefix():
    """测试格式化消息前缀"""
    f = MessageFormatter(max_length=100)
    text = f.format(ExecutionResult(stdout="ok", stderr="", exit_code=0), "")
    assert text.startswith("Kimi Code：")


def test_format_success():
    """测试成功执行格式化"""
    f = MessageFormatter(max_length=1000)
    text = f.format(ExecutionResult(stdout="hello", stderr="", exit_code=0), "")
    assert "执行成功" in text
    assert "标准输出：\nhello" in text


def test_format_failure():
    """测试失败执行格式化"""
    f = MessageFormatter(max_length=1000)
    text = f.format(ExecutionResult(stdout="", stderr="error", exit_code=1), "")
    assert "执行失败" in text
    assert "exit_code=1" in text
    assert "标准错误：\nerror" in text


def test_format_with_diff():
    """测试包含 diff 的格式化"""
    f = MessageFormatter(max_length=1000)
    text = f.format(
        ExecutionResult(stdout="ok", stderr="", exit_code=0),
        "diff content",
    )
    assert "代码变更：\ndiff content" in text


def test_format_with_result_diff():
    """测试使用 result.diff 字段的格式化"""
    f = MessageFormatter(max_length=1000)
    text = f.format(
        ExecutionResult(stdout="ok", stderr="", exit_code=0, diff="result diff"),
        "",
    )
    assert "代码变更：\nresult diff" in text


def test_format_diff_param_priority():
    """测试 diff 参数优先于 result.diff"""
    f = MessageFormatter(max_length=1000)
    text = f.format(
        ExecutionResult(stdout="ok", stderr="", exit_code=0, diff="result diff"),
        "param diff",
    )
    assert "代码变更：\nparam diff" in text


def test_format_max_length():
    """测试最大长度截断"""
    f = MessageFormatter(max_length=20)
    text = f.format(ExecutionResult(stdout="a" * 100, stderr="", exit_code=0), "")
    assert len(text) <= 20
    assert text.endswith("...")


def test_format_empty_result():
    """测试空结果格式化"""
    f = MessageFormatter(max_length=1000)
    text = f.format(ExecutionResult(stdout="", stderr="", exit_code=0), "")
    assert "执行成功" in text
