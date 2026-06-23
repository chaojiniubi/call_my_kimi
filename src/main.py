"""主入口模块

提供 main() 协程作为服务启动入口，负责：
- 加载配置
- 初始化各组件（LLM、解析器、规划器、执行器、适配器、状态管理器）
- 注册消息处理回调并启动飞书 WebSocket 监听
"""

import asyncio
from pathlib import Path

from src.config import load_config
from src.adapters.feishu import FeishuAdapter
from src.adapters.kimi_code import KimiCodeAdapter
from src.core.git import GitOperator
from src.core.orchestrator import AgentOrchestrator
from src.core.parser import CommandParser
from src.core.planner import TaskPlanner
from src.core.executor import Executor
from src.core.state import StateManager
from src.llm.client import LLMClient
from src.models.message import IncomingMessage, OutgoingMessage


async def main():
    """主协程：初始化服务并启动飞书消息监听"""
    cfg = load_config(Path("config.yaml"))
    llm = LLMClient(cfg.llm)
    parser = CommandParser()
    planner = TaskPlanner(llm)
    executor = Executor(cfg, KimiCodeAdapter(cfg.tools["kimi_code"].command))
    adapter = FeishuAdapter(
        cfg.platform.app_id,
        cfg.platform.app_secret,
        cfg.security.whitelist,
        cfg.platform.encrypt_key,
    )
    state = StateManager()
    git = GitOperator()

    # Agent 编排器（当 cfg.agent.enabled 为 true 时使用）
    orchestrator = AgentOrchestrator(cfg, adapter)

    async def handle(msg: IncomingMessage) -> None:
        """处理用户消息

        根据配置选择 Agent 模式或旧版硬编码模式。
        """
        if cfg.agent.enabled:
            out = await orchestrator.handle(msg)
            await adapter.send(out)
            return
        await handle_legacy(msg)

    async def handle_legacy(msg: IncomingMessage) -> None:
        """旧版硬编码消息处理（作为 Agent 未启用时的回退）"""
        text = msg.text.strip()

        # 0. 问候与帮助
        if text.lower() in ("你好", "您好", "哈喽", "hi", "hello", "你是谁", "你能做什么", "帮助", "help", "?") or "功能" in text:
            await adapter.send(
                OutgoingMessage(
                    user_id=msg.user_id,
                    text=(
                        "你好！我是 Call My Kimi，你的本地代码助手 🤖\n\n"
                        "我可以帮你：\n"
                        "• 在电脑上打开 workspace 里的项目\n"
                        "• 调用 Kimi Code 修改代码\n"
                        "• 把改动结果反馈给你\n"
                        "• 你确认后回复「推送」或「push」执行 git push\n\n"
                        "例如：\n"
                        "• 帮我把 call_my_kimi 的 README 补充一下使用说明\n"
                        "• 帮我改一下 call_my_kimi：优化 README\n"
                        "• 在 call_my_kimi 里给 README 加一段快速开始"
                    ),
                )
            )
            return

        # 1. 查看 Kimi Code 版本
        if text.lower() in ("查看kimi版本", "kimi版本", "kimi --version", "version", "--version"):
            result = await KimiCodeAdapter(cfg.tools["kimi_code"].command).version()
            if result.exit_code == 0:
                version_text = result.stdout.strip() or result.stderr.strip() or "无法获取版本信息"
                reply = f"Kimi Code：{version_text}"
            else:
                reply = (
                    "获取 Kimi Code 版本失败\n"
                    f"{result.stderr.strip() or result.stdout.strip() or '未知错误'}"
                )
            await adapter.send(
                OutgoingMessage(
                    user_id=msg.user_id,
                    text=reply,
                )
            )
            return

        # 2. 检查是否有待执行的复杂计划
        pending = state.get_pending(msg.user_id)
        if pending and text == "执行":
            out = await executor.run(pending)
            await adapter.send(out)
            return

        # 3. 推送命令
        if text in ("推送", "push"):
            path = state.get_last_project(msg.user_id)
            if path:
                _, out, err = await git.push(Path(path))
                await adapter.send(
                    OutgoingMessage(
                        user_id=msg.user_id, text=f"推送结果：{out or err}"
                    )
                )
            else:
                await adapter.send(
                    OutgoingMessage(
                        user_id=msg.user_id, text="没有待推送的项目"
                    )
                )
            return

        # 4. 解析新命令
        cmd = parser.parse(msg.text, msg.user_id)
        if not cmd:
            await adapter.send(
                OutgoingMessage(
                    user_id=msg.user_id,
                    text=(
                        "我没太听懂，可以这样跟我说：\n"
                        "• 帮我把 call_my_kimi 的 README 补充一下使用说明\n"
                        "• 帮我改一下 call_my_kimi：优化 README\n"
                        "• 在 call_my_kimi 里给 README 加一段快速开始"
                    ),
                )
            )
            return

        # 5. 规划任务复杂度
        decision = planner.decide(cmd)
        if decision.complexity == "complex":
            state.set_pending(cmd.user_id, cmd)
            await adapter.send(
                OutgoingMessage(
                    user_id=msg.user_id,
                    text=f"计划：{decision.reason}\n回复'执行'开始。",
                )
            )
            return

        # 6. 直接执行简单任务
        out = await executor.run(cmd)
        state.set_last_project(
            cmd.user_id, str(Path(cfg.security.workspace) / cmd.project)
        )
        await adapter.send(out)

    await adapter.start(handle)


if __name__ == "__main__":
    asyncio.run(main())
