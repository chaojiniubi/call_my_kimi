"""Agent 编排器模块

负责按用户实例化 Agent、注册工具、串联各核心组件，对外提供统一的消息处理入口。
"""

from pathlib import Path

from loguru import logger

from src.adapters.base import CodeAssistantAdapter, PlatformAdapter
from src.adapters.kimi_code import KimiCodeAdapter
from src.agent import Agent, ConversationMemory, ToolRegistry, UserConfirmation
from src.config import Settings
from src.core.executor import Executor
from src.core.git import GitOperator
from src.core.state import StateManager
from src.llm.client import LLMClient
from src.models.message import IncomingMessage, OutgoingMessage
from src.utils.security import is_safe_path
from src.tools import (
    DirectoryCreateTool,
    DirectoryDeleteTool,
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
        self._agents: dict[str, Agent] = {}
        self._kimi_pending_project: set[str] = set()
        self._kimi_pending_exit: set[str] = set()
        self._kimi_project_choices: dict[str, list[str]] = {}
        self.confirmation = UserConfirmation(
            timeout_seconds=self.cfg.agent.confirmation_timeout
        )

    def _build_registry(self) -> ToolRegistry:
        """构建并注册所有工具"""
        registry = ToolRegistry()
        workspace = self.cfg.security.workspace
        registry.register(KimiVersionTool(self.ai))
        registry.register(ExecuteTaskTool(self.executor, self.state, workspace))
        registry.register(GitPushTool(self.git, self.state, workspace))
        registry.register(GitStatusTool(self.git, self.state, workspace))
        registry.register(ListProjectsTool(workspace))
        registry.register(HelpInfoTool())
        # OS 级工具
        registry.register(FileReadTool(workspace))
        registry.register(FileWriteTool(workspace))
        registry.register(FileDeleteTool(workspace))
        registry.register(DirectoryCreateTool(workspace))
        registry.register(DirectoryDeleteTool(workspace))
        registry.register(ListDirectoryTool(workspace))
        registry.register(GrepFilesTool(workspace))
        registry.register(RunCommandTool(workspace))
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
            "8. 一旦工具结果足以回答用户，立即停止调用工具，直接回复用户。"
        )

    def _get_or_create_agent(self, user_id: str) -> Agent:
        """获取或创建用户的 Agent 实例"""
        if user_id not in self._agents:
            memory = ConversationMemory(system_prompt=self._build_system_prompt())
            confirmation = UserConfirmation(
                timeout_seconds=self.cfg.agent.confirmation_timeout
            )
            self._agents[user_id] = Agent(
                llm=self.llm,
                tools=self.registry,
                memory=memory,
                confirmation=confirmation,
                max_iterations=self.cfg.agent.max_iterations,
            )
        return self._agents[user_id]

    async def handle(self, msg: IncomingMessage) -> OutgoingMessage:
        """处理用户消息"""
        user_id = msg.user_id
        text = msg.text.strip()
        logger.debug(
            "处理消息: user_id={}, text={!r}, kimi_mode={}, pending_project={}",
            user_id,
            text,
            self._is_kimi_mode(user_id),
            user_id in self._kimi_pending_project,
        )

        # 1. Kimi 直连模式
        if self._is_kimi_mode(user_id):
            return await self._handle_kimi_mode(user_id, msg)

        # 2. 等待用户回复项目名以进入 Kimi 模式
        if user_id in self._kimi_pending_project:
            project = self._resolve_project_choice(user_id, text)
            if not is_safe_path(self.cfg.security.workspace, project):
                return OutgoingMessage(
                    user_id=user_id,
                    text=f"项目名不合法：{project}，请提供 workspace 下的相对路径。",
                )
            path = Path(self.cfg.security.workspace) / project
            if not path.exists() or not path.is_dir():
                return OutgoingMessage(
                    user_id=user_id,
                    text=f"项目未找到：{project}，请检查项目名后重新输入。",
                )
            self._kimi_pending_project.discard(user_id)
            self._enter_kimi_mode(user_id, project)
            logger.info("进入 Kimi 直连模式: user_id={}, project={}", user_id, project)
            return OutgoingMessage(
                user_id=user_id,
                text=f"已进入 Kimi 直连模式，项目：{project}。"
                     f"后续消息将直接转发给 Kimi Code。"
                     f"回复「退出kimi code」可立即退出。",
            )

        # 3. 检测进入 Kimi 模式意图
        if self._detect_enter_intent(text):
            return self._ask_kimi_project(user_id)

        # 4. 正常主 Agent 流程
        agent = self._get_or_create_agent(user_id)
        try:
            result = await agent.run(text, user_id)
        except Exception as exc:
            return OutgoingMessage(
                user_id=user_id,
                text=f"Agent 处理失败：{exc}",
            )
        return OutgoingMessage(user_id=user_id, text=result.text)

    def _detect_enter_intent(self, text: str) -> bool:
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
            raw = self.llm.ask(prompt).strip()
            logger.debug("进入意图识别: text={}, raw={!r}", text, raw)
            cleaned = raw.lower().strip(".。!！?？")
            # 只要模型明确返回 true（允许少量标点）就进入
            result = cleaned == "true" or ("true" in cleaned and "false" not in cleaned)
            logger.info("进入意图识别结果: text={}, result={}", text, result)
            return result
        except Exception as exc:
            logger.warning("进入意图识别异常: {}", exc)
            return False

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
            text=f"请选择你要操作的 workspace 项目，回复序号（如 1）或项目名即可：\n{projects_text}",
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
        """进入 Kimi 直连模式"""
        project_path = str(Path(self.cfg.security.workspace) / project)
        self.state.set_kimi_session(user_id, project, project_path)

    def _exit_kimi_mode(self, user_id: str) -> None:
        """退出 Kimi 直连模式"""
        self.state.clear_kimi_session(user_id)
        self._kimi_pending_project.discard(user_id)
        self._kimi_pending_exit.discard(user_id)
        self._kimi_project_choices.pop(user_id, None)
        self._cleanup_kimi_temp_files(user_id)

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
        force, immediate = self._detect_exit_intent(text)

        if force and immediate:
            self._exit_kimi_mode(user_id)
            return OutgoingMessage(
                user_id=user_id,
                text="已退出 Kimi 直连模式，主 Agent 接管。",
            )

        if force:
            self._kimi_pending_exit.add(user_id)
            return OutgoingMessage(
                user_id=user_id,
                text="当前正在 Kimi 直连模式，回复「确认」退出，回复「取消」继续。",
            )

        if user_id in self._kimi_pending_exit:
            if self.confirmation.is_approval(text):
                self._exit_kimi_mode(user_id)
                return OutgoingMessage(
                    user_id=user_id,
                    text="已退出 Kimi 直连模式，主 Agent 接管。",
                )
            if self.confirmation.is_denial(text):
                self._kimi_pending_exit.discard(user_id)
                return OutgoingMessage(
                    user_id=user_id,
                    text="继续 Kimi 直连模式。",
                )
            return OutgoingMessage(
                user_id=user_id,
                text="请回复「确认」退出，或「取消」继续。",
            )

        prompt = self._build_kimi_prompt(msg)
        if not prompt:
            return OutgoingMessage(
                user_id=user_id,
                text="未能识别到有效内容，请发送文字或图片/视频。",
            )

        session = self.state.get_kimi_session(user_id)
        logger.info("Kimi 直连模式转发: user_id={}, project_path={}, prompt={!r}", user_id, session.project_path, prompt)
        if isinstance(self.ai, KimiCodeAdapter):
            result = await self.ai.execute_prompt(session.project_path, prompt)
        else:
            result = await self.ai.execute(session.project_path, prompt)
        logger.debug(
            "Kimi 执行结果: exit_code={}, stdout={!r}, stderr={!r}",
            result.exit_code,
            result.stdout,
            result.stderr,
        )
        output = result.stdout or ""
        if result.stderr:
            output += f"\n[stderr]\n{result.stderr}"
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
        return OutgoingMessage(
            user_id=user_id,
            text=output or "Kimi Code 未返回输出。",
        )

    def _detect_exit_intent(self, text: str) -> tuple[bool, bool]:
        """检测退出意图

        Returns:
            (是否命中退出, 是否立即退出)
        """
        normalized = text.lower().replace(" ", "")
        cfg = self.cfg.agent.kimi_mode
        for phrase in cfg.force_exit_phrases:
            if normalized == phrase.lower().replace(" ", ""):
                return True, True
        for phrase in cfg.ambiguous_exit_phrases:
            if normalized == phrase.lower().replace(" ", ""):
                return True, False
        return False, False
