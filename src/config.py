from pathlib import Path

import yaml
from pydantic import BaseModel


class FeishuPlatformConfig(BaseModel):
    """飞书平台配置"""

    app_id: str = ""
    app_secret: str = ""
    encrypt_key: str = ""


class QQPlatformConfig(BaseModel):
    """QQ 平台配置"""

    app_id: str = ""
    app_secret: str = ""
    is_sandbox: bool = False
    intents: dict[str, bool] | None = None


class PlatformConfig(BaseModel):
    """平台配置

    支持多平台同时配置，通过 active 字段选择当前激活的平台。
    """

    active: str = "feishu"
    feishu: FeishuPlatformConfig = FeishuPlatformConfig()
    qq: QQPlatformConfig = QQPlatformConfig()


class FeishuSecurityConfig(BaseModel):
    """飞书安全配置"""

    whitelist: list[str] = []


class SecurityConfig(BaseModel):
    """安全配置

    workspace 为全局共享；飞书支持独立白名单。
    若飞书白名单为空，则回退到全局 whitelist。
    QQ 为私有化个人使用场景，不限制白名单。
    """

    workspace: str
    whitelist: list[str] = []
    feishu: FeishuSecurityConfig = FeishuSecurityConfig()


class LLMConfig(BaseModel):
    """LLM 配置"""

    provider: str
    model: str
    api_key: str
    base_url: str = ""


class ToolConfig(BaseModel):
    """工具配置"""

    command: str
    default_timeout: int = 600


class BehaviorConfig(BaseModel):
    """行为配置"""

    auto_push: bool = False
    max_output_length: int = 3000


class KimiModeConfig(BaseModel):
    """Kimi 直连模式配置"""

    force_exit_phrases: list[str] = [
        "退出kimi code",
        "关闭kimi code",
        "结束kimi code",
    ]
    ambiguous_exit_phrases: list[str] = [
        "退出",
        "结束",
        "关闭",
    ]
    timeout_seconds: float = 1800.0


class AgentConfig(BaseModel):
    """Agent 配置"""

    enabled: bool = False
    max_iterations: int = 5
    confirmation_timeout: float = 300.0
    system_prompt: str = ""
    kimi_mode: KimiModeConfig = KimiModeConfig()


class ContextConfig(BaseModel):
    """上下文管理配置"""

    max_tokens: int = 128000
    warning_threshold: float = 0.8
    kimi_first_check: int = 10
    kimi_repeat_check: int = 5


class LoggingConfig(BaseModel):
    """日志配置"""

    level: str = "INFO"
    rotation: str = "00:00"
    retention: str = "7 days"


class Settings(BaseModel):
    """全局配置模型"""

    language: str = "zh"
    platform: PlatformConfig
    security: SecurityConfig
    llm: LLMConfig
    tools: dict[str, ToolConfig]
    behavior: BehaviorConfig = BehaviorConfig()
    agent: AgentConfig = AgentConfig()
    context: ContextConfig = ContextConfig()
    logging: LoggingConfig = LoggingConfig()


def load_config(path: Path) -> Settings:
    """从 YAML 文件加载配置"""
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return Settings(**data)
