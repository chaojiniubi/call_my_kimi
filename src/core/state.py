"""状态管理模块

提供 StateManager 用于管理用户会话状态，包括：
- 待执行的复杂任务计划
- 用户最近操作的项目路径
- 待用户确认的危险操作
- Kimi 直连会话（含历史会话管理，支持持久化）
"""

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from time import time

from loguru import logger

from src.models.message import Command


@dataclass
class PendingApproval:
    """待用户确认的操作"""

    tool_name: str
    arguments: dict
    description: str
    created_at: float = field(default_factory=time)


@dataclass
class KimiSession:
    """Kimi 直连会话状态"""

    project: str
    project_path: str
    started_at: float = field(default_factory=time)
    # 当前使用的 Kimi session ID（用于 -r 参数恢复）
    session_id: str | None = None
    # 模式开关
    # thinking_mode: 是否展示完整思考/工具过程
    # plan_mode: 计划模式（只读探索 + 生成方案）
    # auto_mode: 全自动模式（自动批准 + 自动忽略提问）
    # yolo_mode: 自动批准普通工具调用
    thinking_mode: bool = False
    plan_mode: bool = False
    auto_mode: bool = False
    yolo_mode: bool = False


@dataclass
class KimiHistoryItem:
    """Kimi 历史会话条目"""

    session_id: str
    preview: str  # 会话摘要（通常为用户第一条消息）
    updated_at: float = field(default_factory=time)  # 最后活跃时间


class StateManager:
    """状态管理器

    管理每个用户的会话状态，支持：
    - 设置/获取待执行的命令
    - 设置/获取最近操作的项目路径
    - 设置/获取待确认的危险操作
    - 设置/获取 Kimi 直连会话
    - 管理 Kimi 历史会话（按 user_id + project 维度，持久化到本地 JSON）
    """

    # 从 Kimi 回复文本中提取 session ID 的正则
    _SESSION_ID_RE = re.compile(
        r"To resume this session: kimi\s+(?:-r|--resume)\s+(session_[a-f0-9-]+)",
        re.IGNORECASE,
    )

    def __init__(self, storage_dir: str | Path | None = None):
        """初始化状态管理器

        Args:
            storage_dir: 持久化存储目录，默认使用 ~/.call_my_kimi
        """
        self._plans = {}
        self._last_projects = {}
        self._pending_approvals = {}
        self._kimi_sessions = {}
        # user_id -> project，记录 Agent 调用 enter_kimi_mode 后待进入的项目
        self._pending_kimi_enter: dict[str, str] = {}
        # (user_id, project) -> list[KimiHistoryItem] 历史会话
        self._kimi_history: dict[tuple[str, str], list[KimiHistoryItem]] = {}

        if storage_dir is None:
            storage_dir = Path.home() / ".call_my_kimi"
        self._storage_dir = Path(storage_dir)
        self._storage_dir.mkdir(parents=True, exist_ok=True)
        self._history_file = self._storage_dir / "kimi_history.json"
        self._load_kimi_history()

    def _load_kimi_history(self) -> None:
        """从本地文件加载 Kimi 历史会话"""
        if not self._history_file.exists():
            return
        try:
            with open(self._history_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            # data 格式: {"user_id|project": [{"session_id": ..., "preview": ..., "updated_at": ...}, ...]}
            for key, items in data.items():
                if "|" not in key:
                    continue
                user_id, project = key.split("|", 1)
                if not isinstance(items, list):
                    continue
                history = []
                for item in items:
                    if not isinstance(item, dict):
                        continue
                    sid = item.get("session_id")
                    preview = item.get("preview", "")
                    updated_at = item.get("updated_at", 0)
                    if isinstance(sid, str) and sid:
                        history.append(
                            KimiHistoryItem(
                                session_id=sid,
                                preview=str(preview) if preview else "",
                                updated_at=float(updated_at) if updated_at else time(),
                            )
                        )
                if history:
                    self._kimi_history[(user_id, project)] = history
            logger.info("加载 Kimi 历史会话: {} 条记录", len(self._kimi_history))
        except Exception as exc:
            logger.warning("加载 Kimi 历史会话失败: {}", exc)

    def _save_kimi_history(self) -> None:
        """保存 Kimi 历史会话到本地文件（使用临时文件 + 原子重命名，避免写入中断损坏）"""
        try:
            data = {
                f"{user_id}|{project}": [asdict(item) for item in items]
                for (user_id, project), items in self._kimi_history.items()
                if items
            }
            tmp_file = self._history_file.with_suffix(".json.tmp")
            with open(tmp_file, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            tmp_file.replace(self._history_file)
        except Exception as exc:
            logger.warning("保存 Kimi 历史会话失败: {}", exc)

    def set_pending(self, user_id: str, cmd: Command) -> None:
        """设置用户待执行的命令"""
        self._plans[user_id] = cmd

    def get_pending(self, user_id: str) -> Command | None:
        """获取并移除用户待执行的命令"""
        return self._plans.pop(user_id, None)

    def set_last_project(self, user_id: str, path: str) -> None:
        """设置用户最近操作的项目路径"""
        self._last_projects[user_id] = path

    def get_last_project(self, user_id: str) -> str | None:
        """获取用户最近操作的项目路径"""
        return self._last_projects.get(user_id)

    def set_pending_approval(self, user_id: str, approval: PendingApproval) -> None:
        """设置用户待确认的操作"""
        self._pending_approvals[user_id] = approval

    def get_pending_approval(self, user_id: str) -> PendingApproval | None:
        """获取用户待确认的操作"""
        return self._pending_approvals.get(user_id)

    def clear_pending_approval(self, user_id: str) -> None:
        """清除用户待确认的操作"""
        self._pending_approvals.pop(user_id, None)

    def set_kimi_session(
        self, user_id: str, project: str, project_path: str, session_id: str | None = None
    ) -> None:
        """设置用户的 Kimi 直连会话

        Args:
            user_id: 用户标识
            project: 项目名称
            project_path: 项目路径
            session_id: Kimi CLI 的 session ID（用于 -r 恢复），None 表示新建/继续上一个
        """
        self._kimi_sessions[user_id] = KimiSession(
            project=project,
            project_path=project_path,
            session_id=session_id,
        )

    def get_kimi_session(self, user_id: str) -> KimiSession | None:
        """获取用户的 Kimi 直连会话"""
        return self._kimi_sessions.get(user_id)

    def clear_kimi_session(self, user_id: str) -> None:
        """清除用户的 Kimi 直连会话"""
        self._kimi_sessions.pop(user_id, None)

    # ── Kimi 进入待处理状态 ──

    def set_pending_kimi_enter(self, user_id: str, project: str) -> None:
        """设置待进入 Kimi 模式的项目"""
        self._pending_kimi_enter[user_id] = project

    def get_pending_kimi_enter(self, user_id: str) -> str | None:
        """获取并清除待进入 Kimi 模式的项目"""
        return self._pending_kimi_enter.pop(user_id, None)

    # ── Kimi 历史会话管理 ──

    def get_kimi_history(self, user_id: str, project: str) -> list[KimiHistoryItem]:
        """获取用户在指定项目上的 Kimi 历史会话列表（按时间排序，最新的在最后）"""
        return list(self._kimi_history.get((user_id, project), []))

    def add_kimi_history(
        self, user_id: str, project: str, session_id: str, preview: str = ""
    ) -> None:
        """记录或更新一个 Kimi 会话到历史

        Args:
            user_id: 用户标识
            project: 项目名称
            session_id: Kimi 会话 ID
            preview: 会话摘要（首次记录时使用，后续更新不覆盖）
        """
        key = (user_id, project)
        history = self._kimi_history.setdefault(key, [])
        now = time()

        # 查找是否已存在
        for item in history:
            if item.session_id == session_id:
                item.updated_at = now
                return

        # 新会话，添加记录
        history.append(
            KimiHistoryItem(
                session_id=session_id,
                preview=preview or "新会话",
                updated_at=now,
            )
        )

        # 最多保留 10 个历史会话
        if len(history) > 10:
            self._kimi_history[key] = history[-10:]

        self._save_kimi_history()

    def extract_session_id(self, text: str) -> str | None:
        """从 Kimi CLI 回复文本中提取 session ID

        Kimi 会在回复末尾附加：
        "To resume this session: kimi -r session_xxxxxx"

        Returns:
            session_id 或 None
        """
        match = self._SESSION_ID_RE.search(text)
        if match:
            return match.group(1)
        return None
