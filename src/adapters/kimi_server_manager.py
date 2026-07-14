"""Kimi Code Server 生命周期管理

负责在本地启动并维护 `kimi server` 进程：
- 通过 `http://127.0.0.1:58627/api/v1/meta` 健康检查判断服务是否存活
- 未存活时调用 `kimi server run --keep-alive --dangerous-bypass-auth`
- 提供停止服务的方法

默认使用单例模式，避免多个 adapter 实例重复启动 server。
"""

from __future__ import annotations

import asyncio
import subprocess
from pathlib import Path

import httpx

from loguru import logger


class KimiServerManager:
    """Kimi Code Server 进程管理器"""

    DEFAULT_BASE_URL = "http://127.0.0.1:58627"
    DEFAULT_COMMAND = "kimi"

    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        command: str = DEFAULT_COMMAND,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.command = command
        self._process: asyncio.subprocess.Process | None = None

    async def is_running(self) -> bool:
        """检查 server 是否已启动且健康"""
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                response = await client.get(f"{self.base_url}/api/v1/meta")
                return response.status_code == 200
        except Exception:
            return False

    async def ensure_running(self) -> None:
        """确保 server 正在运行；未运行则启动"""
        if await self.is_running():
            logger.debug("Kimi server 已运行")
            return

        logger.info("正在启动 Kimi server...")
        # 使用后台守护进程模式启动，--keep-alive 保证空闲不退出
        proc = await asyncio.create_subprocess_exec(
            self.command,
            "server",
            "run",
            "--keep-alive",
            "--dangerous-bypass-auth",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        self._process = proc

        # 等待服务健康
        for _ in range(30):
            if await self.is_running():
                logger.info("Kimi server 启动成功")
                return
            if proc.returncode is not None:
                stdout, stderr = await proc.communicate()
                raise RuntimeError(
                    f"Kimi server 启动失败（exit={proc.returncode}）："
                    f"{stderr.decode() or stdout.decode()}"
                )
            await asyncio.sleep(1)
        raise RuntimeError("Kimi server 启动超时")

    async def stop(self) -> None:
        """停止 Kimi server 进程"""
        if self._process is not None and self._process.returncode is None:
            self._process.terminate()
            try:
                await asyncio.wait_for(self._process.wait(), timeout=10)
            except asyncio.TimeoutError:
                self._process.kill()
                await self._process.wait()

        # 兜底：调用 CLI kill
        try:
            proc = await asyncio.create_subprocess_exec(
                self.command,
                "server",
                "kill",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            await proc.wait()
        except Exception as exc:
            logger.warning("调用 kimi server kill 失败：{}", exc)

    @classmethod
    def kill_sync(cls, command: str = DEFAULT_COMMAND) -> None:
        """同步停止服务，供退出信号处理使用"""
        try:
            subprocess.run(
                [command, "server", "kill"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
                timeout=15,
            )
        except Exception as exc:
            logger.warning("同步停止 Kimi server 失败：{}", exc)
