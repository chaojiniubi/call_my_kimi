from src.utils.logger import _redact_message, get_logger


def test_get_logger():
    logger = get_logger("test")
    assert logger is not None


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
