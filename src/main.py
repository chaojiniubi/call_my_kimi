"""主入口模块

提供 main() 协程作为服务启动入口，负责：
- 解析命令行参数与环境变量
- 加载配置
- 初始化日志
- 执行启动前校验
- 初始化 Agent 编排器
- 注册消息处理回调并启动飞书 WebSocket 监听
- 处理优雅关闭信号
"""

import argparse
import asyncio
import os
import signal
import sys
from pathlib import Path

from loguru import logger

from src.adapters.feishu import FeishuAdapter
from src.adapters.kimi_code import KimiCodeAdapter
from src.config import Settings, load_config
from src.core.orchestrator import AgentOrchestrator
from src.models.message import IncomingMessage, OutgoingMessage


def parse_args() -> argparse.Namespace:
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description="Call My Kimi 本地 Agent 服务 / Local agent service"
    )
    parser.add_argument(
        "--config",
        type=str,
        default="config.yaml",
        help="配置文件路径（默认：config.yaml）/ Path to config file (default: config.yaml)",
    )
    return parser.parse_args()


def resolve_config_path(args: argparse.Namespace) -> Path:
    """解析最终配置文件路径

    优先级：环境变量 CALL_MY_KIMI_CONFIG > 命令行 --config > 默认 config.yaml
    """
    env_path = os.environ.get("CALL_MY_KIMI_CONFIG")
    if env_path:
        return Path(env_path)
    return Path(args.config)


def setup_logging(cfg: Settings) -> None:
    """初始化 loguru 日志配置"""
    level = getattr(cfg.logging, "level", None)
    if not isinstance(level, str):
        level = "INFO"
    rotation = getattr(cfg.logging, "rotation", "00:00")
    if not isinstance(rotation, str):
        rotation = "00:00"
    retention = getattr(cfg.logging, "retention", "7 days")
    if not isinstance(retention, str):
        retention = "7 days"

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
    )
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    logger.add(
        log_dir / "app.log",
        level=level.upper(),
        rotation=rotation,
        retention=retention,
        encoding="utf-8",
    )


async def pre_flight_check(cfg: Settings, ai: KimiCodeAdapter) -> None:
    """启动前基础校验

    - 检查 workspace 目录是否存在且可写
    - 检查 kimi 命令是否可执行
    """
    workspace = Path(cfg.security.workspace)
    if not workspace.exists():
        raise FileNotFoundError(f"workspace 目录不存在：{workspace}")
    if not workspace.is_dir():
        raise NotADirectoryError(f"workspace 路径不是目录：{workspace}")

    test_file = workspace / ".write_test"
    try:
        test_file.write_text("ok", encoding="utf-8")
        test_file.unlink(missing_ok=True)
    except OSError as exc:
        raise PermissionError(f"workspace 目录不可写：{workspace}") from exc

    result = await ai.version()
    if result.exit_code != 0:
        raise RuntimeError(
            f"Kimi Code CLI 不可用：{result.stderr or result.stdout or '未知错误'}"
        )
    logger.info("Kimi Code CLI 版本检查通过：{}", result.stdout.strip())


async def main(config_path: Path | None = None) -> None:
    """主协程：初始化服务并启动飞书消息监听

    Args:
        config_path: 配置文件路径，为 None 时使用默认路径 config.yaml。
            命令行入口会通过 __main__ 块解析 --config 参数并传入。
    """
    if config_path is None:
        config_path = Path("config.yaml")

    try:
        cfg = load_config(config_path)
    except Exception as exc:
        # 日志尚未初始化，使用 stderr 输出
        print(f"加载配置失败（{config_path}）：{exc}", file=sys.stderr)
        sys.exit(1)

    setup_logging(cfg)
    logger.info("Call My Kimi 启动中...")
    logger.info("配置文件：{}", config_path.resolve())
    logger.info("workspace：{}", cfg.security.workspace)

    adapter = FeishuAdapter(
        cfg.platform.app_id,
        cfg.platform.app_secret,
        cfg.security.whitelist,
        cfg.security.workspace,
        cfg.platform.encrypt_key,
    )
    ai = KimiCodeAdapter(cfg.tools["kimi_code"].command)

    try:
        await pre_flight_check(cfg, ai)
    except Exception as exc:
        logger.error("启动前校验失败：{}", exc)
        sys.exit(1)

    orchestrator = AgentOrchestrator(cfg, adapter, ai=ai)
    shutdown_event = asyncio.Event()

    def _on_shutdown_signal() -> None:
        """收到关闭信号时触发"""
        logger.info("收到关闭信号，开始优雅关闭...")
        shutdown_event.set()

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, _on_shutdown_signal)
        except (NotImplementedError, ValueError):
            # Windows 不支持 SIGTERM 信号处理，回退到 signal.signal
            signal.signal(sig, lambda _signum, _frame: _on_shutdown_signal())

    async def handle(msg: IncomingMessage) -> None:
        """处理用户消息"""
        try:
            out = await orchestrator.handle(msg)
            await adapter.send(out)
        except Exception as exc:
            logger.exception("消息处理异常：{}", exc)
            try:
                await adapter.send(
                    OutgoingMessage(
                        user_id=msg.user_id,
                        text=orchestrator.catalog.get("orchestrator.generic_error"),
                    )
                )
            except Exception as send_exc:
                logger.error("发送错误提示失败：{}", send_exc)

    async def _wait_shutdown() -> None:
        """等待关闭信号"""
        await shutdown_event.wait()

    ws_task = asyncio.create_task(adapter.start(handle))
    shutdown_task = asyncio.create_task(_wait_shutdown())

    try:
        done, pending = await asyncio.wait(
            [ws_task, shutdown_task],
            return_when=asyncio.FIRST_COMPLETED,
        )
        if ws_task in done and ws_task.exception():
            raise ws_task.exception()
    finally:
        logger.info("正在停止服务...")
        shutdown_task.cancel()
        try:
            await shutdown_task
        except asyncio.CancelledError:
            pass
        try:
            await adapter.stop()
        except Exception as exc:
            logger.warning("停止飞书适配器时出错：{}", exc)
        try:
            await ai._server_manager.stop()
        except Exception as exc:
            logger.warning("停止 Kimi server 时出错：{}", exc)
        ws_task.cancel()
        try:
            await ws_task
        except asyncio.CancelledError:
            pass
        logger.info("服务已停止")


if __name__ == "__main__":
    args = parse_args()
    config_path = resolve_config_path(args)
    asyncio.run(main(config_path))
