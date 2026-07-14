"""Agent 编排器模块

负责按用户实例化 Agent、注册工具、串联各核心组件，对外提供统一的消息处理入口。
"""

from pathlib import Path
from typing import Any

from loguru import logger

from src.adapters.base import CodeAssistantAdapter, PlatformAdapter
from src.adapters.kimi_code import KimiCodeAdapter, KimiModeFlags
from src.agent import Agent, ConversationMemory, ToolRegistry, UserConfirmation
from src.agent.context_manager import ContextManager
from src.config import Settings
from src.core.executor import Executor
from src.core.git import GitOperator
from src.core.kimi_commands import KimiCommandAction, KimiCommandHandler
from src.core.state import KimiSession, StateManager
from src.llm.client import LLMClient
from src.models.message import IncomingMessage, OutgoingMessage
from src.utils.security import is_safe_path
from src.tools import (
    ContextClearTool,
    ContextCompactTool,
    ContextStatusTool,
    DirectoryCreateTool,
    DirectoryDeleteTool,
    EnterKimiModeTool,
    ExecuteTaskTool,
    FileDeleteTool,
    FileReadTool,
    FileWriteTool,
    GitPushTool,
    GitStatusTool,
    GrepFilesTool,
    HelpInfoTool,
    KimiVersionTool,
    ListDirectoryTool,
    ListProjectsTool,
    RunCommandTool,
)


class AgentOrchestrator:
    """Agent 编排器

    每个用户拥有独立的 Agent 实例，隔离对话记忆和确认状态。
    """

    # 直连 Kimi 意图关键词（不区分大小写、忽略空格）
    DIRECT_KIMI_KEYWORDS = {
        "直连kimi", "直连 kimi",
        "进入kimi", "进入 kimi", "进入kimi模式", "进入 kimi 模式",
        "用kimi", "用 kimi", "使用kimi", "使用 kimi",
        "让kimi", "让 kimi",
        "kimi直连", "kimi 直连", "kimi模式", "kimi 模式",
        "启动kimi", "启动 kimi", "打开kimi", "打开 kimi",
    }

    def __init__(
        self,
        cfg: Settings,
        adapter: PlatformAdapter,
        ai: CodeAssistantAdapter | None = None,
    ):
        self.cfg = cfg
        self.adapter = adapter
        self.llm = LLMClient(cfg.llm)
        self.state = StateManager()
        self.git = GitOperator()
        self.ai = ai or KimiCodeAdapter(cfg.tools["kimi_code"].command)
        self.executor = Executor(cfg, self.ai, self.git)
        self.registry = self._build_registry()
        self.kimi_cmd = KimiCommandHandler(self.state)
        self._agents: dict[str, Agent] = {}
        self._monitors: dict[str, ContextManager] = {}
        self._kimi_pending_project: set[str] = set()
        self._kimi_pending_exit: set[str] = set()
        self._kimi_pending_session_switch: set[str] = set()  # 等待用户选择切换目标 session
        self._kimi_session_switch_choices: dict[str, list[Any]] = {}  # user_id -> 切换候选会话条目列表
        self._kimi_project_choices: dict[str, list[str]] = {}
        self.confirmation = UserConfirmation(
            timeout_seconds=self.cfg.agent.confirmation_timeout
        )

    def _build_registry(self, monitor: ContextManager | None = None, memory: ConversationMemory | None = None) -> ToolRegistry:
        """构建并注册所有工具"""
        registry = ToolRegistry()
        workspace = self.cfg.security.workspace
        registry.register(KimiVersionTool(self.ai))
        registry.register(ExecuteTaskTool(self.executor, self.state, workspace))
        registry.register(GitPushTool(self.git, self.state, workspace))
        registry.register(GitStatusTool(self.git, self.state, workspace))
        registry.register(ListProjectsTool(workspace))
        registry.register(HelpInfoTool())
        registry.register(EnterKimiModeTool(self.state))
        # OS 级工具
        registry.register(FileReadTool(workspace))
        registry.register(FileWriteTool(workspace))
        registry.register(FileDeleteTool(workspace))
        registry.register(DirectoryCreateTool(workspace))
        registry.register(DirectoryDeleteTool(workspace))
        registry.register(ListDirectoryTool(workspace))
        registry.register(GrepFilesTool(workspace))
        registry.register(RunCommandTool(workspace))
        # 上下文管理工具（动态注册，需要 monitor 和 memory）
        if monitor and memory:
            registry.register(ContextStatusTool(monitor, memory))
            registry.register(ContextCompactTool(monitor, memory, self.llm))
            registry.register(ContextClearTool(monitor, memory))
        return registry

    def _build_system_prompt(self) -> str:
        """构建 system prompt"""
        custom = self.cfg.agent.system_prompt.strip()
        if custom:
            return custom
        return (
            "你是 Call My Kimi，一个本地代码助手。你通过飞书私聊接收用户指令，"
            "调用本地 Kimi Code CLI 修改 workspace 下的项目代码。\n"
            "规则：\n"
            "1. 根据用户意图选择合适工具，不要编造参数。\n"
            "2. 执行代码修改前，确保项目存在；不确定时可先调用 list_projects。\n"
            "3. git_push 是危险操作，系统会要求用户确认，你只需调用工具即可。\n"
            "4. 回复简洁、自然，使用中文。\n"
            "5. 如果用户请求不清晰，主动询问必要信息。\n"
            "6. 未经用户明确要求，禁止创建新项目、新目录或新文件；"
            "禁止擅自修改或删除任何文件。读操作和列目录不受此限。\n"
            "7. 用户问候、询问能力、查看版本、列出项目等请求，"
            "应分别调用 help_info、kimi_version、list_projects 等对应工具回答。\n"
            "8. 一旦工具结果足以回答用户，立即停止调用工具，直接回复用户。\n"
            "9. 上下文管理：\n"
            "   - 用户询问上下文状态时，调用 context_status 工具查询。\n"
            "   - 用户要求压缩上下文时，调用 context_compact 工具。\n"
            "   - 用户要求清空记忆时，调用 context_clear 工具（危险操作，需确认）。\n"
            "   - 如果上下文使用率超过 80%，主动提醒用户并建议压缩。\n"
            "10. Kimi 直连模式：\n"
            "   - 当用户想要直接与 Kimi Code CLI 交互（如'直连kimi'、'我要直接跟 kimi 说'）时，"
            "     调用 enter_kimi_mode 工具。\n"
            "   - 如果用户已明确指定项目名，传入 project 参数；"
            "     如果用户没有指定项目名，必须调用 enter_kimi_mode 工具且不传入 project 参数，"
            "     由系统列出完整项目列表，禁止自行列举项目或使用'或其他你感兴趣的项目'等模糊表述。\n"
            "   - 进入后用户消息将直接转发给 Kimi Code CLI，你不再参与决策。\n"
            "   - 进入后用户可发送'kimi指令'查看所有可用操作。\n"
            "   - 用户回复'退出kimi code'时退出该模式。"
        )

    def _get_or_create_agent(self, user_id: str) -> tuple[Agent, ContextManager]:
        """获取或创建用户的 Agent 实例和上下文监控器"""
        if user_id not in self._agents:
            memory = ConversationMemory(system_prompt=self._build_system_prompt())
            confirmation = UserConfirmation(
                timeout_seconds=self.cfg.agent.confirmation_timeout
            )
            monitor = ContextManager(
                max_tokens=self.cfg.context.max_tokens,
                warning_threshold=self.cfg.context.warning_threshold,
                kimi_first_check=self.cfg.context.kimi_first_check,
                kimi_repeat_check=self.cfg.context.kimi_repeat_check,
            )
            # 动态构建工具注册表，包含上下文管理工具
            registry = self._build_registry(monitor, memory)
            self._agents[user_id] = Agent(
                llm=self.llm,
                tools=registry,
                memory=memory,
                confirmation=confirmation,
                max_iterations=self.cfg.agent.max_iterations,
            )
            self._monitors[user_id] = monitor
        return self._agents[user_id], self._monitors[user_id]

    async def handle(self, msg: IncomingMessage) -> OutgoingMessage:
        """处理用户消息

        Orchestrator 负责：
        1. 已处于 Kimi 模式 → 直接转发
        2. 正在等待选择要直连的项目 → 解析选择并进入
        3. Agent 要求选择项目 → 列出完整项目列表
        4. 其他所有情况 → 交给 Agent 处理
        """
        user_id = msg.user_id
        text = msg.text.strip()
        logger.debug(
            "处理消息: user_id={}, text={!r}, kimi_mode={}",
            user_id,
            text,
            self._is_kimi_mode(user_id),
        )

        # 1. Kimi 直连模式（已处于模式中，直接转发）
        if self._is_kimi_mode(user_id):
            return await self._handle_kimi_mode(user_id, msg)

        # 2. 正在等待用户选择要直连的项目
        if user_id in self._kimi_pending_project:
            project = self._resolve_project_choice(user_id, text)
            self._kimi_pending_project.discard(user_id)
            self._enter_kimi_mode(user_id, project)
            return OutgoingMessage(
                user_id=user_id,
                text=self._build_kimi_enter_message(project),
            )

        # 3. 用户想直连 Kimi（绕过 Agent，避免 Agent 自己概括项目列表）
        if self._is_direct_kimi_request(text):
            project = self._extract_project_from_text(text)
            if project:
                self._enter_kimi_mode(user_id, project)
                return OutgoingMessage(
                    user_id=user_id,
                    text=self._build_kimi_enter_message(project),
                )
            return self._ask_kimi_project(user_id)

        # 4. 其他所有情况交给 Agent
        agent, monitor = self._get_or_create_agent(user_id)

        # 检查上下文使用情况，仅在预警时附加提示
        context_status = monitor.check_agent(agent.memory)
        warning_msg = ""
        if context_status.warning_triggered:
            warning_msg = monitor.get_agent_warning(context_status) + "\n\n"

        try:
            result = await agent.run(text, user_id)

            # Agent 调用 enter_kimi_mode 但没指定项目，需要列出完整项目列表
            # 通过检查 memory 中的 tool result 判断，不依赖 LLM 是否原样返回标记
            if self._agent_asked_for_kimi_project_choice(agent):
                return self._ask_kimi_project(user_id)

            # 检查 Agent 是否调用了 enter_kimi_mode 工具
            pending_project = self.state.get_pending_kimi_enter(user_id)
            if pending_project:
                self._enter_kimi_mode(user_id, pending_project)
                return OutgoingMessage(
                    user_id=user_id,
                    text=self._build_kimi_enter_message(pending_project),
                )
            return OutgoingMessage(user_id=user_id, text=warning_msg + result.text)
        except Exception as exc:
            return OutgoingMessage(
                user_id=user_id,
                text=f"{warning_msg}Agent 处理失败：{exc}",
            )

    async def _detect_enter_intent(self, text: str) -> bool:
        """用 LLM 判断用户是否想进入 Kimi 直连模式"""
        prompt = (
            "判断用户是否想要直接进入 Kimi Code 直连模式，"
            "即绕过主 Agent，把后续消息直接发给 Kimi Code CLI 执行代码修改。\n"
            "仅回答 true 或 false，不要解释。\n"
            "示例：\n"
            "- 我要直接跟 kimi 说 → true\n"
            "- 让 kimi 起来干活 → true\n"
            "- 我要用 kimi code 直接改代码 → true\n"
            "- 帮我改一下 call_my_kimi → false\n"
            "- 你好 → false\n"
            f"用户消息：{text}"
        )
        try:
            raw = (await self.llm.ask(prompt)).strip()
            logger.debug("进入意图识别: text={}, raw={!r}", text, raw)
            cleaned = raw.lower().strip(".。!！?？")
            # 只要模型明确返回 true（允许少量标点）就进入
            result = cleaned == "true" or ("true" in cleaned and "false" not in cleaned)
            logger.info("进入意图识别结果: text={}, result={}", text, result)
            return result
        except Exception as exc:
            logger.warning("进入意图识别异常: {}", exc)
            return False

    @classmethod
    def _is_direct_kimi_request(cls, text: str) -> bool:
        """通过关键词判断用户是否想进入 Kimi 直连模式

        这是 Orchestrator 层面的快速拦截，不依赖 LLM，避免 Agent
        自己生成不完整的项目列表示例。
        """
        normalized = text.lower().replace(" ", "").replace("code", "")
        for kw in cls.DIRECT_KIMI_KEYWORDS:
            if kw.lower().replace(" ", "").replace("code", "") in normalized:
                return True
        return False

    def _extract_project_from_text(self, text: str) -> str | None:
        """从用户文本中提取 workspace 下的项目名

        如果文本中明确包含某个项目目录名，则返回该项目名；
        否则返回 None，需要让用户从完整列表中选择。
        """
        workspace = Path(self.cfg.security.workspace)
        if not workspace.exists():
            return None
        try:
            projects = sorted(
                [p.name for p in workspace.iterdir() if p.is_dir() and not p.name.startswith(".")]
            )
        except Exception as exc:
            logger.warning("列出 workspace 项目失败: {}", exc)
            return None

        normalized = text.lower().replace(" ", "")
        for project in projects:
            if project.lower().replace(" ", "") in normalized:
                return project
        return None

    def _ask_kimi_project(self, user_id: str) -> OutgoingMessage:
        """询问用户要操作的项目，并列出 workspace 下的目录"""
        self._kimi_pending_project.add(user_id)
        workspace = Path(self.cfg.security.workspace)
        try:
            projects = sorted(
                [p.name for p in workspace.iterdir() if p.is_dir() and not p.name.startswith(".")]
            )
            if projects:
                self._kimi_project_choices[user_id] = projects
                projects_text = "\n".join(
                    f"{idx}. {name}" for idx, name in enumerate(projects, start=1)
                )
            else:
                projects_text = "（workspace 下暂无项目目录）"
        except Exception as exc:
            logger.warning("列出 workspace 项目失败: {}", exc)
            projects_text = "（暂时无法列出项目，请直接输入项目名）"
        return OutgoingMessage(
            user_id=user_id,
            text=f"workspace 下全部可选项目如下，请回复序号（如 1）或项目名：\n{projects_text}",
        )

    def _resolve_project_choice(self, user_id: str, text: str) -> str:
        """将用户回复解析为项目名

        支持：
        - 数字序号，如 1、2
        - 中文序数，如 第一个、第二个、第1个
        - 直接输入项目名
        """
        projects = self._kimi_project_choices.get(user_id, [])
        normalized = text.strip().lower().replace(" ", "")

        # 中文序数词映射（覆盖常见前几个）
        chinese_ordinals = {
            "一": 1, "1": 1, "二": 2, "2": 2,
            "三": 3, "3": 3, "四": 4, "4": 4,
            "五": 5, "5": 5, "六": 6, "6": 6,
            "七": 7, "7": 7, "八": 8, "8": 8,
            "九": 9, "9": 9, "十": 10, "10": 10,
        }

        # 尝试匹配「第X个」或「第X」
        if normalized.startswith("第"):
            suffix = normalized[1:].removesuffix("个")
            if suffix in chinese_ordinals:
                idx = chinese_ordinals[suffix] - 1
                if 0 <= idx < len(projects):
                    return projects[idx]

        # 尝试纯数字
        if normalized.isdigit():
            idx = int(normalized) - 1
            if 0 <= idx < len(projects):
                return projects[idx]

        # 默认按项目名处理
        return text.strip()

    def _is_kimi_mode(self, user_id: str) -> bool:
        """用户是否处于 Kimi 直连模式"""
        return self.state.get_kimi_session(user_id) is not None

    def _enter_kimi_mode(self, user_id: str, project: str) -> None:
        """进入 Kimi 直连模式

        默认开启 YOLO 模式；
        默认使用 --continue 继续当前项目上一个会话；
        如果没有上一个会话，Kimi 会自动新建。
        """
        project_path = str(Path(self.cfg.security.workspace) / project)
        self.state.set_kimi_session(user_id, project, project_path, session_id=None)
        session = self.state.get_kimi_session(user_id)
        if session:
            session.yolo_mode = True

    def _build_kimi_enter_message(self, project: str) -> str:
        """构建进入 Kimi 直连模式的提示文本"""
        return (
            f"[系统] 已进入 Kimi 直连模式，项目：{project}。\n"
            f"默认已开启 YOLO 模式（自动批准普通工具调用）。\n"
            f"发送「kimi指令」查看当前支持的功能。\n"
            f"默认继续该项目上一个会话；发送「新建会话」可新建；\n"
            f"发送「切换会话」可查看/切换历史会话；\n"
            f"回复「退出kimi code」可退出。"
        )

    @staticmethod
    def _agent_asked_for_kimi_project_choice(agent: Agent) -> bool:
        """检查 Agent 最近一次工具调用是否是 enter_kimi_mode 且未指定项目

        由于 LLM 可能不会原样返回工具结果中的内部标记，
        因此直接从 agent.memory 中读取 tool result 判断。
        """
        for msg in reversed(agent.memory.messages):
            if msg.role == "tool":
                return (
                    msg.name == "enter_kimi_mode"
                    and "__NEED_PROJECT_CHOICE__" in (msg.content or "")
                )
            if msg.role == "user":
                # 只检查当前这轮用户消息之后的 tool result
                break
        return False

    def _exit_kimi_mode(self, user_id: str) -> None:
        """退出 Kimi 直连模式"""
        self.state.clear_kimi_session(user_id)
        self._kimi_pending_project.discard(user_id)
        self._kimi_pending_exit.discard(user_id)
        self._kimi_pending_session_switch.discard(user_id)
        self._kimi_project_choices.pop(user_id, None)
        self._kimi_session_switch_choices.pop(user_id, None)
        self._cleanup_kimi_temp_files(user_id)
        # 重置 Kimi 模式交互计数
        monitor = self._monitors.get(user_id)
        if monitor:
            monitor.reset_kimi(user_id)

    def _cleanup_kimi_temp_files(self, user_id: str) -> None:
        """清理该用户在直连模式下产生的临时媒体文件"""
        temp_dir = Path(self.cfg.security.workspace) / "temp_file" / user_id
        if not temp_dir.exists():
            return
        try:
            import shutil
            shutil.rmtree(temp_dir)
            logger.info("清理 Kimi 临时文件: user_id={}, path={}", user_id, temp_dir)
        except Exception as exc:
            logger.warning("清理 Kimi 临时文件失败: user_id={}, exc={}", user_id, exc)

    def _build_kimi_prompt(self, msg: IncomingMessage) -> str:
        """将文字与图片/视频路径拼接成 Kimi Code CLI 可识别的 prompt"""
        text = msg.text.strip()
        media_refs: list[str] = []
        for path in msg.image_paths + msg.video_paths:
            posix_path = Path(path).as_posix()
            media_refs.append(f"@{posix_path}")

        if not text and not media_refs:
            return ""
        if not text:
            return f"请分析以下媒体：{' '.join(media_refs)}"
        if not media_refs:
            return text
        return f"{text}\n{' '.join(media_refs)}"

    async def _handle_kimi_mode(self, user_id: str, msg: IncomingMessage) -> OutgoingMessage:
        """处理 Kimi 直连模式下的用户消息"""
        text = msg.text.strip()
        session = self.state.get_kimi_session(user_id)
        if session is None:
            # 理论上不会发生，因为 _is_kimi_mode 已检查
            return OutgoingMessage(user_id=user_id, text="会话状态异常，请重新进入 Kimi 模式。")

        # 0. 正在等待用户选择切换目标
        if user_id in self._kimi_pending_session_switch:
            return await self._handle_session_switch_choice(user_id, text)

        # 1. 统一 Kimi 指令解析（关键词匹配，不调用 LLM）
        pending_exit = user_id in self._kimi_pending_exit
        cmd_result = self.kimi_cmd.handle(user_id, text, pending_exit=pending_exit)

        # 帮助 / 模式切换等可直接本地回复的指令
        if cmd_result.action == KimiCommandAction.NONE and cmd_result.message:
            return OutgoingMessage(user_id=user_id, text=cmd_result.message)
        if cmd_result.action == KimiCommandAction.HELP:
            return OutgoingMessage(user_id=user_id, text=cmd_result.message)

        # 强制退出（无需确认）
        if cmd_result.action == KimiCommandAction.FORCE_EXIT:
            self._exit_kimi_mode(user_id)
            return OutgoingMessage(
                user_id=user_id,
                text="已退出 Kimi 直连模式，主 Agent 接管。",
            )

        # 退出确认
        if cmd_result.action == KimiCommandAction.EXIT_CONFIRM:
            self._exit_kimi_mode(user_id)
            return OutgoingMessage(
                user_id=user_id,
                text="已退出 Kimi 直连模式，主 Agent 接管。",
            )
        if cmd_result.action == KimiCommandAction.EXIT_CANCEL:
            self._kimi_pending_exit.discard(user_id)
            return OutgoingMessage(
                user_id=user_id,
                text="继续 Kimi 直连模式。",
            )

        # 模糊退出（需要确认）
        if cmd_result.action == KimiCommandAction.EXIT:
            self._kimi_pending_exit.add(user_id)
            return OutgoingMessage(
                user_id=user_id,
                text="当前正在 Kimi 直连模式，回复「确认」退出，回复「取消」继续。",
            )

        # 新建会话
        if cmd_result.action == KimiCommandAction.NEW_SESSION:
            return await self._handle_new_session(user_id, session)

        # 切换/查看历史会话
        if cmd_result.action == KimiCommandAction.SWITCH_SESSION:
            return await self._ask_session_switch(user_id, session)

        # 模式切换（思考 / 计划 / YOLO / Auto）
        if cmd_result.action in (
            KimiCommandAction.TOGGLE_THINKING,
            KimiCommandAction.TOGGLE_PLAN,
            KimiCommandAction.TOGGLE_YOLO,
            KimiCommandAction.TOGGLE_AUTO,
        ):
            return OutgoingMessage(user_id=user_id, text=cmd_result.message)

        # 普通消息：转发给当前 Kimi 会话
        return await self._forward_to_kimi(user_id, session, msg)

    async def _handle_new_session(self, user_id: str, session) -> OutgoingMessage:
        """处理新建会话请求：调用 kimi 命令新建会话"""
        # 使用一个极短占位 prompt 触发 kimi 创建新会话并返回 session_id
        result = await self._execute_kimi_prompt(
            session.project_path,
            "ok",
            session_id=None,
            use_continue=False,
            session=session,
        )
        self._save_kimi_session_id(user_id, session, result, preview="")
        if result.exit_code != 0:
            return OutgoingMessage(
                user_id=user_id,
                text=f"新建会话失败：{result.stderr or result.stdout or '未知错误'}",
            )
        return OutgoingMessage(
            user_id=user_id,
            text=(
                f"[系统] 已调用 kimi 命令新建会话。\n"
                f"项目：{session.project}\n"
                f"当前 session：{session.session_id or '（自动继续）'}\n"
                f"现在可以直接发送消息给 Kimi 了。"
            ),
        )

    async def _ask_session_switch(self, user_id: str, session) -> OutgoingMessage:
        """询问用户要切换到哪个历史会话

        优先从 Kimi server 的会话列表中查询，回退到本地历史记录。
        """
        history = await self._fetch_kimi_sessions_for_project(session.project_path)
        if not history:
            return OutgoingMessage(
                user_id=user_id,
                text="当前项目暂无历史会话记录。可发送「新建会话」创建新会话。",
            )

        # 设置等待状态
        self._kimi_pending_session_switch.add(user_id)
        self._kimi_session_switch_choices[user_id] = history

        # 展示最近 5 个，server 返回的列表已按更新时间倒序
        recent = history[:5]
        lines = []
        for i, item in enumerate(recent, 1):
            preview = self._make_session_preview(item.get("last_prompt", ""))
            updated_at = item.get("updated_at", "")
            time_str = self._parse_session_time(updated_at)
            lines.append(f"{i}. {preview}  ·  {time_str}")

        return OutgoingMessage(
            user_id=user_id,
            text=(
                f"项目「{session.project}」最近的历史会话：\n\n"
                + "\n".join(lines)
                + "\n\n"
                + "回复序号（如 1）切换；\n"
                + "回复「取消」保持当前会话。"
            ),
        )

    async def _fetch_kimi_sessions_for_project(
        self, project_path: str
    ) -> list[dict[str, Any]]:
        """从 Kimi server 获取指定项目的会话列表"""
        if not isinstance(self.ai, KimiCodeAdapter):
            return []
        try:
            await self.ai._ensure_server()
            return await self.ai._client.list_sessions_for_project(project_path, limit=10)
        except Exception as exc:
            logger.warning("从 Kimi server 获取会话列表失败：{}", exc)
            return []

    async def _handle_session_switch_choice(self, user_id: str, text: str) -> OutgoingMessage:
        """处理用户选择的切换目标"""
        self._kimi_pending_session_switch.discard(user_id)
        session = self.state.get_kimi_session(user_id)
        choices: list[dict[str, Any]] = self._kimi_session_switch_choices.pop(user_id, [])

        if self._detect_cancel_switch_intent(text):
            return OutgoingMessage(
                user_id=user_id,
                text="已取消切换，继续当前会话。",
            )

        target = self._resolve_session_switch_choice(text, choices)
        if not target:
            return OutgoingMessage(
                user_id=user_id,
                text="未识别到有效选择，已取消切换。继续当前会话。",
            )

        target_sid = target.get("id")
        preview = self._make_session_preview(target.get("last_prompt", ""))
        # 切换到目标 session，使用占位 prompt 确认会话可访问
        if session:
            session.session_id = target_sid
        result = await self._execute_kimi_prompt(
            session.project_path,
            "ok",
            session_id=target_sid,
            use_continue=False,
            session=session,
        )
        self._save_kimi_session_id(user_id, session, result)

        if result.exit_code != 0:
            return OutgoingMessage(
                user_id=user_id,
                text=f"切换会话失败：{result.stderr or result.stdout or '未知错误'}",
            )
        return OutgoingMessage(
            user_id=user_id,
            text=(
                f"[系统] 已切换到历史会话：{preview}\n"
                f"现在可以继续发送消息了。"
            ),
        )

    def _resolve_session_switch_choice(
        self, text: str, choices: list[dict[str, Any]]
    ) -> dict[str, Any] | None:
        """解析用户输入为历史会话条目

        支持：
        - 数字序号（1 = 最近）
        """
        normalized = text.strip().lower().replace(" ", "")
        if not normalized:
            return None

        # 数字序号
        if normalized.isdigit():
            idx = int(normalized) - 1
            recent = choices[:5]
            if 0 <= idx < len(recent):
                return recent[idx]
            return None

        return None

    @staticmethod
    def _parse_session_time(updated_at: str | None) -> str:
        """解析会话更新时间字符串为相对时间"""
        from datetime import datetime, timezone

        if not updated_at:
            return "未知时间"
        try:
            # 处理 ISO 8601 格式，如 2026-07-14T04:38:19.048Z
            dt = datetime.fromisoformat(updated_at.replace("Z", "+00:00"))
            dt = dt.astimezone(timezone.utc)
            return AgentOrchestrator._format_relative_time(dt.timestamp())
        except Exception:
            return "未知时间"

    @staticmethod
    def _format_relative_time(ts: float) -> str:
        """将时间戳格式化为相对时间"""
        from datetime import datetime, timedelta

        now = datetime.now()
        dt = datetime.fromtimestamp(ts)
        delta = now - dt

        if delta < timedelta(seconds=30):
            return "刚刚"
        if delta < timedelta(minutes=1):
            return "几十秒前"
        if delta < timedelta(hours=1):
            return f"{int(delta.total_seconds() // 60)} 分钟前"
        if delta < timedelta(days=1):
            hours = int(delta.total_seconds() // 3600)
            return f"{hours} 小时前"
        if delta < timedelta(days=30):
            return f"{delta.days} 天前"
        if delta < timedelta(days=365):
            months = delta.days // 30
            return f"{months} 个月前"
        return f"{delta.days // 365} 年前"

        # 直接匹配 session_id
        for sid in choices:
            if normalized == sid.lower():
                return sid
        for sid in choices:
            if normalized in sid.lower():
                return sid

        return None

    async def _forward_to_kimi(
        self,
        user_id: str,
        session,
        msg: IncomingMessage,
    ) -> OutgoingMessage:
        """将用户消息转发给 Kimi Code CLI"""
        prompt = self._build_kimi_prompt(msg)
        if not prompt:
            return OutgoingMessage(
                user_id=user_id,
                text="未能识别到有效内容，请发送文字或图片/视频。",
            )

        session_id = session.session_id if session else None
        result = await self._execute_kimi_prompt(
            session.project_path,
            prompt,
            session_id=session_id,
            use_continue=(session_id is None),
            session=session,
        )
        self._save_kimi_session_id(user_id, session, result, preview=prompt)

        # 上下文检查（后台，不中断对话）
        await self._check_kimi_context(user_id, session, session_id)

        return self._build_kimi_output_message(user_id, result)

    async def _execute_kimi_prompt(
        self,
        project_path: str,
        prompt: str,
        session_id: str | None,
        use_continue: bool,
        session=None,
    ):
        """调用 Kimi Code Adapter 执行 prompt

        如果传入 session，会根据 session 上的模式标志构造 KimiModeFlags。
        """
        mode_flags = KimiModeFlags()
        thinking_mode = False
        if isinstance(session, KimiSession):
            mode_flags = KimiModeFlags(
                thinking=session.thinking_mode,
                plan=session.plan_mode,
                auto=session.auto_mode,
                yolo=session.yolo_mode,
            )
            thinking_mode = session.thinking_mode

        logger.info(
            "Kimi 调用: project_path={}, session_id={}, use_continue={}, "
            "mode_flags={}, prompt={!r}",
            project_path, session_id, use_continue,
            mode_flags, prompt,
        )
        if isinstance(self.ai, KimiCodeAdapter):
            return await self.ai.execute_prompt(
                project_path, prompt,
                session_id=session_id,
                use_continue=use_continue,
                mode_flags=mode_flags,
                thinking_mode=thinking_mode,
            )
        return await self.ai.execute(project_path, prompt)

    def _save_kimi_session_id(
        self, user_id: str, session, result, preview: str = ""
    ) -> None:
        """从 Kimi 回复中提取并保存 session ID"""
        if not session:
            return
        # 优先使用 KimiCodeAdapter 从 stream-json 中提取的 session_id
        extracted_sid = result.session_id or self.state.extract_session_id(result.stdout or "")
        if extracted_sid:
            session.session_id = extracted_sid
            # 清理摘要：去除占位 prompt，限制长度
            clean_preview = self._make_session_preview(preview)
            self.state.add_kimi_history(
                user_id, session.project, extracted_sid, preview=clean_preview
            )
            logger.info("保存 Kimi session ID: user_id={}, session_id={}", user_id, extracted_sid)

    @staticmethod
    def _make_session_preview(preview: str) -> str:
        """生成会话摘要

        - 去除占位命令和多余空白
        - 限制长度
        """
        if not preview:
            return "新会话"
        # 占位 prompt 不用于摘要
        placeholders = {"ok", "继续", "你好"}
        if preview.strip().lower() in placeholders:
            return "新会话"
        # 取第一行，去除前后空白
        first_line = preview.strip().split("\n")[0].strip()
        if not first_line:
            return "新会话"
        # 限制长度（中文约 20 字，英文约 40 字符）
        max_len = 30
        if len(first_line) > max_len:
            first_line = first_line[:max_len] + "..."
        return first_line

    async def _check_kimi_context(self, user_id: str, session, session_id: str | None) -> None:
        """检查 Kimi 上下文使用情况（不中断用户对话）"""
        monitor = self._monitors.get(user_id)
        if not monitor or not session:
            return
        check_prompt = monitor.track_kimi(user_id)
        if not check_prompt:
            return
        logger.info("Kimi 模式上下文检查: user_id={}", user_id)
        check_result = await self._execute_kimi_prompt(
            session.project_path,
            check_prompt,
            session_id=session_id,
            use_continue=(session_id is None),
            session=session,
        )
        if check_result.stdout and "[CONTEXT_WARNING]" in check_result.stdout:
            warning_text = self._extract_context_warning(check_result.stdout)
            # 这里不直接修改 result，由调用方决定如何展示
            # 目前简单记录日志，避免覆盖主回复
            logger.info("Kimi 上下文预警: user_id={}, warning={}", user_id, warning_text)

    def _build_kimi_output_message(self, user_id: str, result) -> OutgoingMessage:
        """根据 Kimi 执行结果构建输出消息"""
        if "No model configured" in result.stderr or "login" in result.stderr.lower():
            return OutgoingMessage(
                user_id=user_id,
                text=(
                    "Kimi Code CLI 尚未配置模型或登录。\n"
                    "请在运行本服务的终端执行：\n"
                    "  kimi\n"
                    "然后在 TUI 中使用 /login 登录，或设置默认模型。\n"
                    "也可在 Kimi Code 配置文件中设置 default_model。\n"
                    "配置完成后重新进入 Kimi 直连模式即可。"
                ),
            )
        output = result.stdout or ""
        if result.stderr:
            output += f"\n[stderr]\n{result.stderr}"
        return OutgoingMessage(
            user_id=user_id,
            text=output or "Kimi Code 未返回输出。",
        )

    @staticmethod
    def _detect_cancel_switch_intent(text: str) -> bool:
        """检测取消切换意图"""
        patterns = ["取消", "不切换", "暂不", "先不", "no", "n"]
        normalized = text.strip().lower().replace(" ", "")
        return normalized in [p.lower().replace(" ", "") for p in patterns]

    @staticmethod
    def _extract_context_warning(stdout: str) -> str:
        """从 Kimi 回复中提取上下文警告信息"""
        lines = stdout.split("\n")
        for line in lines:
            if "[CONTEXT_WARNING]" in line:
                return line.replace("[CONTEXT_WARNING]", "").strip()
        return "上下文使用率较高，建议压缩。"

