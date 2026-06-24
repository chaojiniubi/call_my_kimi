"""主入口模块

提供 main() 协程作为服务启动入口，负责：
- 加载配置
- 初始化 Agent 编排器
- 注册消息处理回调并启动飞书 WebSocket 监听
"""

import asyncio
from pathlib import Path

from src.config import load_config
from src.adapters.feishu import FeishuAdapter
from src.adapters.kimi_code import KimiCodeAdapter
from src.core.orchestrator import AgentOrchestrator
from src.models.message import IncomingMessage


async def main():
    """主协程：初始化服务并启动飞书消息监听"""
    cfg = load_config(Path("config.yaml"))
    adapter = FeishuAdapter(
        cfg.platform.app_id,
        cfg.platform.app_secret,
        cfg.security.whitelist,
        cfg.security.workspace,
        cfg.platform.encrypt_key,
    )
    ai = KimiCodeAdapter(cfg.tools["kimi_code"].command)
    orchestrator = AgentOrchestrator(cfg, adapter, ai=ai)

    async def handle(msg: IncomingMessage) -> None:
        """处理用户消息"""
        out = await orchestrator.handle(msg)
        await adapter.send(out)

    await adapter.start(handle)


if __name__ == "__main__":
    asyncio.run(main())
