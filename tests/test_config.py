from src.config import load_config


def test_load_config_language(tmp_path):
    cfg = tmp_path / "config.yaml"
    cfg.write_text("""
language: "en"
platform:
  active: feishu
  feishu:
    app_id: cli_test
    app_secret: secret
  qq: {}
security:
  workspace: /tmp/workspace
  whitelist: []
  feishu:
    whitelist: [ou_test]
  qq:
    whitelist: []
llm:
  provider: openai
  model: gpt-4o-mini
  api_key: key
tools:
  shell:
    command: bash
    default_timeout: 600
""")
    s = load_config(cfg)
    assert s.language == "en"


def test_load_config(tmp_path):
    cfg = tmp_path / "config.yaml"
    cfg.write_text("""
language: "zh"
platform:
  active: qq
  feishu:
    app_id: cli_test
    app_secret: secret
    encrypt_key: "ef_key"
  qq:
    app_id: qq_test
    app_secret: qq_secret
    is_sandbox: true
    intents:
      public_messages: true
security:
  workspace: /tmp/workspace
  whitelist: [global_user]
  feishu:
    whitelist: [ou_test]
llm:
  provider: openai
  model: gpt-4o-mini
  api_key: key
  base_url: https://api.example.com
tools:
  shell:
    command: bash
    default_timeout: 600
behavior:
  auto_push: false
  max_output_length: 3000
""")
    s = load_config(cfg)
    assert s.language == "zh"
    assert s.platform.active == "qq"
    assert s.platform.feishu.app_id == "cli_test"
    assert s.platform.feishu.app_secret == "secret"
    assert s.platform.feishu.encrypt_key == "ef_key"
    assert s.platform.qq.app_id == "qq_test"
    assert s.platform.qq.app_secret == "qq_secret"
    assert s.platform.qq.is_sandbox is True
    assert s.platform.qq.intents == {"public_messages": True}
    assert s.security.workspace == "/tmp/workspace"
    assert s.security.whitelist == ["global_user"]
    assert s.security.feishu.whitelist == ["ou_test"]
    assert s.llm.provider == "openai"
    assert s.llm.model == "gpt-4o-mini"
    assert s.llm.api_key == "key"
    assert s.llm.base_url == "https://api.example.com"
    assert s.tools["shell"].command == "bash"
    assert s.tools["shell"].default_timeout == 600
    assert s.behavior.auto_push is False
    assert s.behavior.max_output_length == 3000


def test_kimi_mode_config_defaults():
    from src.config import KimiModeConfig

    cfg = KimiModeConfig()
    assert "退出kimi code" in cfg.force_exit_phrases
    assert "退出" in cfg.ambiguous_exit_phrases
    assert cfg.timeout_seconds == 1800


def test_agent_config_has_kimi_mode():
    from src.config import AgentConfig

    cfg = AgentConfig()
    assert cfg.kimi_mode.timeout_seconds == 1800
