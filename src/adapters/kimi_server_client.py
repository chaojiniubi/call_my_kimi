"""Kimi Code Server HTTP 客户端

封装本地 Kimi server（REST API）的常用操作：
- 会话管理（创建、更新 profile、恢复）
- Prompt 提交
- 状态轮询与消息拉取
- 审批与问题处理

服务端通过 `kimi server run --keep-alive --dangerous-bypass-auth` 启动，
默认监听 http://127.0.0.1:58627，且关闭鉴权。
"""

from __future__ import annotations

import asyncio
import json
import os
from dataclasses import dataclass
from typing import Any

import httpx

from src.models.message import ExecutionResult


class KimiServerError(Exception):
    """Kimi Server 返回业务错误"""

    def __init__(self, msg: str, code: int | None = None, request_id: str | None = None):
        super().__init__(msg)
        self.code = code
        self.request_id = request_id


@dataclass
class KimiSessionInfo:
    """简化后的会话信息"""

    session_id: str
    status: str
    cwd: str


class KimiServerClient:
    """Kimi Code Server REST API 客户端

    所有接口返回统一信封 `{code, msg, data, request_id}`，
    本客户端会自动解包并在 code != 0 时抛出 KimiServerError。
    """

    def __init__(self, base_url: str = "http://127.0.0.1:58627") -> None:
        self.base_url = base_url.rstrip("/")
        self._client = httpx.AsyncClient(base_url=self.base_url, timeout=30)

    async def close(self) -> None:
        await self._client.aclose()

    async def _request(
        self,
        method: str,
        path: str,
        **kwargs: Any,
    ) -> Any:
        response = await self._client.request(method, path, **kwargs)
        try:
            payload = response.json()
        except json.JSONDecodeError as exc:
            raise KimiServerError(
                f"无法解析响应：{response.text[:200]}",
                code=response.status_code,
            ) from exc

        code = payload.get("code")
        if code != 0:
            raise KimiServerError(
                payload.get("msg", f"请求失败：{path}"),
                code=code,
                request_id=payload.get("request_id"),
            )
        return payload.get("data")

    async def meta(self) -> dict[str, Any]:
        """获取服务器元数据，用于健康检查"""
        return await self._request("GET", "/api/v1/meta")

    async def create_session(
        self,
        cwd: str,
        title: str = "call_my_kimi",
        agent_config: dict[str, Any] | None = None,
    ) -> KimiSessionInfo:
        """创建新会话"""
        payload: dict[str, Any] = {
            "title": title,
            "metadata": {"cwd": cwd},
        }
        if agent_config:
            payload["agent_config"] = agent_config
        data = await self._request("POST", "/api/v1/sessions", json=payload)
        return KimiSessionInfo(
            session_id=data["id"],
            status=data["status"],
            cwd=data["metadata"]["cwd"],
        )

    async def update_profile(
        self,
        session_id: str,
        agent_config: dict[str, Any] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """更新会话资料（如 agent_config、metadata）"""
        payload: dict[str, Any] = {}
        if agent_config:
            payload["agent_config"] = agent_config
        if metadata:
            payload["metadata"] = metadata
        return await self._request(
            "POST",
            f"/api/v1/sessions/{session_id}/profile",
            json=payload,
        )

    async def get_status(self, session_id: str) -> dict[str, Any]:
        """获取会话实时状态"""
        return await self._request("GET", f"/api/v1/sessions/{session_id}/status")

    async def list_sessions(
        self,
        include_archive: bool = False,
        page_size: int = 100,
    ) -> list[dict[str, Any]]:
        """列出所有会话（按更新时间倒序，最新的在最前）"""
        params: dict[str, Any] = {
            "include_archive": include_archive,
            "exclude_empty": True,
            "page_size": page_size,
        }
        data = await self._request("GET", "/api/v1/sessions", params=params)
        items = data.get("items", [])
        # 服务器返回按创建/更新时间倒序，确保最新在最前
        return items

    async def list_sessions_for_project(
        self,
        project_path: str,
        include_archive: bool = False,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        """列出指定项目路径下的会话"""
        try:
            target = os.path.normcase(os.path.abspath(project_path))
        except Exception:
            return []
        all_items = await self.list_sessions(include_archive=include_archive)
        result = []
        for item in all_items:
            cwd = item.get("metadata", {}).get("cwd", "")
            if not cwd:
                continue
            try:
                item_path = os.path.normcase(os.path.abspath(cwd))
            except Exception:
                continue
            if item_path == target:
                result.append(item)
            if len(result) >= limit:
                break
        return result

    async def list_messages(
        self,
        session_id: str,
        role: str | None = None,
        after_id: str | None = None,
        page_size: int = 100,
    ) -> list[dict[str, Any]]:
        """列出会话消息"""
        params: dict[str, Any] = {"page_size": page_size}
        if role:
            params["role"] = role
        if after_id:
            params["after_id"] = after_id
        data = await self._request(
            "GET",
            f"/api/v1/sessions/{session_id}/messages",
            params=params,
        )
        return data.get("items", [])

    async def submit_prompt(
        self,
        session_id: str,
        text: str,
        mode_overrides: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """提交用户 prompt

        Args:
            session_id: 会话 ID
            text: 用户输入文本
            mode_overrides: 可覆盖 permission_mode / plan_mode / thinking 等
        """
        payload: dict[str, Any] = {
            "content": [{"type": "text", "text": text}],
        }
        if mode_overrides:
            payload.update(mode_overrides)
        return await self._request(
            "POST",
            f"/api/v1/sessions/{session_id}/prompts",
            json=payload,
        )

    async def list_pending_approvals(self, session_id: str) -> list[dict[str, Any]]:
        """列出待审批请求"""
        data = await self._request(
            "GET",
            f"/api/v1/sessions/{session_id}/approvals",
            params={"status": "pending"},
        )
        return data.get("items", [])

    async def resolve_approval(
        self,
        session_id: str,
        approval_id: str,
        decision: str = "approved",
    ) -> dict[str, Any]:
        """处理审批请求"""
        return await self._request(
            "POST",
            f"/api/v1/sessions/{session_id}/approvals/{approval_id}",
            json={"decision": decision},
        )

    async def list_pending_questions(self, session_id: str) -> list[dict[str, Any]]:
        """列出待回答问题"""
        data = await self._request(
            "GET",
            f"/api/v1/sessions/{session_id}/questions",
            params={"status": "pending"},
        )
        return data.get("items", [])

    async def dismiss_question(self, session_id: str, question_id: str) -> dict[str, Any]:
        """忽略问题（非交互模式下通常选择忽略）"""
        return await self._request(
            "POST",
            f"/api/v1/sessions/{session_id}/questions/{question_id}:dismiss",
            json={},
        )

    async def execute_prompt(
        self,
        project_path: str,
        task: str,
        session_id: str | None = None,
        use_continue: bool = False,
        mode_flags: dict[str, Any] | None = None,
        thinking_mode: bool = False,
        timeout: int = 600,
    ) -> ExecutionResult:
        """高层封装：创建/复用会话，提交 prompt，轮询并返回最终回复

        Args:
            project_path: 项目工作目录
            task: 用户任务
            session_id: 复用已有会话；None 时创建新会话
            use_continue: 是否继续上一个会话（当前通过 session_id 复用实现）
            mode_flags: 模式参数，如 {"permission_mode": "yolo", "plan_mode": True,
                "thinking": "detailed"}
            thinking_mode: 是否保留完整思考/工具过程
            timeout: 最长等待时间（秒）

        Returns:
            ExecutionResult: 最终输出、stderr（API 错误信息）和 exit_code
        """
        mode_flags = mode_flags or {}
        if "thinking" not in mode_flags:
            mode_flags["thinking"] = "detailed" if thinking_mode else "none"

        try:
            if session_id:
                # 复用会话时，模式通过 submit_prompt 的 mode_overrides 临时覆盖，
                # 避免 update_profile 对某些历史会话返回 "Session was not found"
                info = KimiSessionInfo(session_id=session_id, status="idle", cwd=project_path)
            else:
                info = await self.create_session(
                    cwd=project_path,
                    agent_config=mode_flags,
                )

            # 记录提交前最新一条消息 ID，用于只获取本轮新增回复
            # list_messages 按时间倒序返回，第一条即为最新
            before_messages = await self.list_messages(info.session_id)
            last_before_id = before_messages[0]["id"] if before_messages else None

            await self.submit_prompt(info.session_id, task, mode_overrides=mode_flags)

            # 轮询直到完成或需要人工介入
            deadline = asyncio.get_event_loop().time() + timeout
            while asyncio.get_event_loop().time() < deadline:
                status = await self.get_status(info.session_id)
                state = status.get("status")

                if state == "idle":
                    break
                if state in ("awaiting_approval", "awaiting_question"):
                    # 非交互模式下尝试自动通过/忽略
                    await self._auto_resolve_interrupts(info.session_id, state)
                await asyncio.sleep(1)
            else:
                return ExecutionResult(
                    stdout="",
                    stderr=f"Kimi server 执行超时（{timeout}s）",
                    exit_code=1,
                    session_id=info.session_id,
                )

            messages = await self.list_messages(
                info.session_id,
                role="assistant",
                after_id=last_before_id,
            )
            output = self._render_messages(messages, thinking_mode=thinking_mode)
            return ExecutionResult(
                stdout=output,
                stderr="",
                exit_code=0,
                session_id=info.session_id,
            )
        except KimiServerError as exc:
            return ExecutionResult(
                stdout="",
                stderr=f"Kimi server error: {exc} (code={exc.code}, request_id={exc.request_id})",
                exit_code=1,
            )

    async def _auto_resolve_interrupts(self, session_id: str, state: str) -> None:
        """非交互模式下自动处理审批/问题"""
        if state == "awaiting_approval":
            approvals = await self.list_pending_approvals(session_id)
            for approval in approvals:
                await self.resolve_approval(
                    session_id,
                    approval["approval_id"],
                    decision="approved",
                )
        elif state == "awaiting_question":
            questions = await self.list_pending_questions(session_id)
            for question in questions:
                await self.dismiss_question(session_id, question["question_id"])

    @staticmethod
    def _render_messages(messages: list[dict[str, Any]], thinking_mode: bool = False) -> str:
        """将消息列表渲染为最终回复文本

        无论是否开启思考模式，都只向用户展示 assistant 的 text 内容。
        thinking/tool_use/tool_result 等中间过程仅用于服务端推理，不输出给用户。
        """
        parts: list[str] = []
        for message in messages:
            if message.get("role") != "assistant":
                continue
            for content in message.get("content", []):
                if content.get("type") == "text":
                    text = content.get("text", "")
                    if text:
                        parts.append(text)
        return "\n\n".join(parts)
