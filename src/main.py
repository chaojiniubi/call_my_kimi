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
        cfg.platform.app_id, cfg.platform.app_secret, cfg.security.whitelist
    )
    state = StateManager()
    git = GitOperator()

    async def handle(msg: IncomingMessage) -> None:
        """处理用户消息

        支持以下交互：
        - "帮我把 <项目> 的 <任务>"：解析命令并执行
        - "执行"：执行之前保存的复杂任务计划
        - "推送"/"push"：将最近操作的项目推送到远程
        """
        text = msg.text.strip()

        # 1. 检查是否有待执行的复杂计划
        pending = state.get_pending(msg.user_id)
        if pending and text == "执行":
            out = await executor.run(pending)
            await adapter.send(out)
            return

        # 2. 推送命令
        if text in ("推送", "push"):
            path = state.get_last_project(msg.user_id)
            if path:
                code, out, err = await git.push(Path(path))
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

        # 3. 解析新命令
        cmd = parser.parse(msg.text, msg.user_id)
        if not cmd:
            await adapter.send(
                OutgoingMessage(
                    user_id=msg.user_id,
                    text="格式不对，请说：帮我把 <项目名> 的 <任务>",
                )
            )
            return

        # 4. 规划任务复杂度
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

        # 5. 直接执行简单任务
        out = await executor.run(cmd)
        state.set_last_project(
            cmd.user_id, str(Path(cfg.security.workspace) / cmd.project)
        )
        await adapter.send(out)

    await adapter.start(handle)


if __name__ == "__main__":
    asyncio.run(main())
