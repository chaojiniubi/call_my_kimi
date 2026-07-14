import re
import sys
from pathlib import Path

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
    if record.get("exception"):
        # loguru 的 record["exception"] 是 RecordException(type, value, traceback) 或 None
        exc = record["exception"]
        if hasattr(exc, "value") and exc.value is not None:
            exc_value = exc.value
            # 脱敏异常构造参数后重建异常值，保持类型不变
            redacted_args = tuple(
                _redact_message(str(arg)) for arg in exc_value.args
            ) if exc_value.args else ()
            record["exception"] = exc._replace(value=type(exc_value)(*redacted_args))
    return True


def get_logger(name: str):
    return logger.bind(name=name)


def setup_loguru_sinks(
    log_dir: Path,
    level: str = "INFO",
    rotation: str = "1 day",
    retention: str = "7 days",
) -> None:
    """配置 loguru 的 stderr 与文件 sink

    由 src.main.setup_logging 在加载配置后调用，避免模块级硬编码配置与主程序冲突。
    """
    logger.remove()
    logger.add(
        sys.stderr,
        level=level.upper(),
        format=(
            "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
            "<level>{message}</level>"
        ),
        filter=_sink_filter,
    )
    log_dir.mkdir(exist_ok=True)
    logger.add(
        log_dir / "app.log",
        level=level.upper(),
        rotation=rotation,
        retention=retention,
        encoding="utf-8",
        filter=_sink_filter,
    )
