from loguru._recattrs import RecordException

from src.utils.logger import _redact_message, _sink_filter


def test_redact_app_secret():
    """验证 app_secret 被脱敏"""
    msg = "app_secret: xxxxxxxxxxxxxxxx"
    assert "***" in _redact_message(msg)
    assert "xxxxxxxxxxxxxxxx" not in _redact_message(msg)


def test_redact_api_key():
    """验证 api_key 被脱敏"""
    msg = "api_key = sk-abcdefghijklmnopqrstuvwxyz"
    redacted = _redact_message(msg)
    assert "sk-abc" not in redacted
    assert "***" in redacted


def test_redact_token():
    """验证 token 格式被脱敏"""
    msg = "Authorization: Bearer abcdef1234567890"
    redacted = _redact_message(msg)
    assert "abcdef1234567890" not in redacted
    assert "***" in redacted


def test_redact_encrypt_key():
    """验证 encrypt_key 被脱敏"""
    msg = "encrypt_key: supersecretvalue"
    redacted = _redact_message(msg)
    assert "supersecretvalue" not in redacted
    assert "***" in redacted


def test_sink_filter_redacts_message():
    """验证 _sink_filter 对普通消息脱敏"""
    record = {"message": "api_key=sk-secret123", "exception": None}
    assert _sink_filter(record) is True
    assert "secret123" not in record["message"]
    assert "***" in record["message"]


def test_sink_filter_keeps_record_exception_fields():
    """验证 _sink_filter 脱敏异常值后保留异常类型与 traceback"""
    exc_value = ValueError("api_key=sk-secret123")
    exc = RecordException(type(exc_value), exc_value, None)
    record = {"message": "safe message", "exception": exc}
    assert _sink_filter(record) is True
    assert record["exception"].type is type(exc_value)
    assert record["exception"].traceback is None
    # 异常类型保持，消息参数被脱敏
    assert type(record["exception"].value) is type(exc_value)
    assert "secret123" not in str(record["exception"].value)
    assert "***" in str(record["exception"].value)


