"""集成冒烟测试

验证 main() 入口能正确初始化各组件并注册消息处理回调，
不依赖外部服务（全部 mock）。
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from src.main import main


@pytest.mark.asyncio
async def test_integration_smoke(mocker):
    """main() 能正常初始化所有组件并启动适配器监听"""
    cfg = mocker.MagicMock()
    cfg.platform.active = "feishu"
    cfg.platform.feishu.app_id = "cli_test"
    cfg.platform.feishu.app_secret = "secret"
    cfg.platform.feishu.encrypt_key = "ef_key"
    cfg.platform.qq.app_id = ""
    cfg.security.workspace = "/tmp/ws"
    cfg.security.whitelist = ["global_1"]
    cfg.security.feishu.whitelist = ["ou_1"]
    cfg.llm.provider = "openai"
    cfg.llm.model = "gpt-4o-mini"
    cfg.llm.api_key = "key"
    cfg.tools = {"kimi_code": mocker.MagicMock(default_timeout=600, command="kimi")}
    cfg.behavior.max_output_length = 1000

    mocker.patch("src.main.load_config", return_value=cfg)
    mocker.patch("src.main.setup_logging")
    mocker.patch("src.main.pre_flight_check", return_value=None)
    mocker.patch("src.main.KimiCodeAdapter")
    mocker.patch("src.main.AgentOrchestrator")

    # 模拟 adapter.start 立即返回，避免阻塞事件循环
    mock_adapter_cls = mocker.patch("src.main.FeishuAdapter")
    mock_adapter = MagicMock()
    mock_adapter.start = AsyncMock()
    mock_adapter.stop = AsyncMock()
    mock_adapter_cls.return_value = mock_adapter

    await main()

    # 断言各组件被正确初始化（使用平台独立白名单）
    mock_adapter_cls.assert_called_once_with(
        "cli_test", "secret", ["ou_1"], "/tmp/ws", "ef_key"
    )
    mock_adapter.start.assert_awaited_once()
    # 验证 start 被传入一个 callable
    handler = mock_adapter.start.call_args[0][0]
    assert callable(handler)
