import re
import sys

from loguru import logger


# 需要脱敏的敏感字段模式
_SENSITIVE_PATTERNS = [
    re.compile(r"(app_id\s*[:=]\s*['\"]?)([^\s'\"]{4,})", re.IGNORECASE),
    re.compile(r"(app_secret\s*[:=]\s*['\"]?)([^\s'\"]{4,})", re.IGNORECASE),
    re.compile(r"(api_key\s*[:=]\s*['\"]?)([^\s'\"]{4,})", re.IGNORECASE),
    re.compile(r"(encrypt_key\s*[:=]\s*['\"]?)([^\s'\"]{4,})", re.IGNORECASE),
    # 通用 token 格式：sk-xxx、cli-xxx、t-xxx 等
    re.compile(r"\b((?:sk-|cli-|t-|Bearer\s+)[a-zA-Z0-9_-]{8,})\b", re.IGNORECASE),
]


def _redact_message(message: str) -> str:
    """对日志消息中的敏感信息进行脱敏处理

    将 app_id、app_secret、api_key、encrypt_key 及 token 值替换为 ***。
    """
    for pat in _SENSITIVE_PATTERNS:
        message = pat.sub(lambda m: m.group(1) + "***" if len(m.groups()) > 1 else "***", message)
    return message


def _sink_filter(record) -> bool:
    """loguru sink 过滤器，对消息进行脱敏"""
    record["message"] = _redact_message(record["message"])
    if "exception" in record and record["exception"]:
        exc = record["exception"]
        if hasattr(exc, "value") and exc.value:
            exc_str = str(exc.value)
            record["exception"] = type(exc)(_redact_message(exc_str))
    return True


def get_logger(name: str):
    return logger.bind(name=name)


logger.remove()
logger.add(sys.stderr, level="INFO", filter=_sink_filter)
logger.add("logs/app.log", rotation="1 day", retention="7 days", filter=_sink_filter)
