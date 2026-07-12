"""测试 Orchestrator 核心流程

验证：
- Kimi 模式已处于时直接转发
- 非 Kimi 模式交给 Agent 处理
- 上下文预警附加到回复
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from src.core.orchestrator import AgentOrchestrator
from src.models.message import IncomingMessage, OutgoingMessage


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def orch():
    cfg = MagicMock()
    cfg.security.workspace = "/workspace"
    cfg.agent.kimi_mode.force_exit_phrases = ["退出kimi code"]
    cfg.agent.kimi_mode.ambiguous_exit_phrases = ["退出"]
    cfg.agent.kimi_mode.timeout_seconds = 1800
    cfg.context.max_tokens = 128000
    cfg.context.warning_threshold = 0.8
    cfg.context.kimi_first_check = 10
    cfg.context.kimi_repeat_check = 5
    adapter = MagicMock()
    ai = MagicMock()
    return AgentOrchestrator(cfg, adapter, ai=ai)


@pytest.mark.anyio
async def test_kimi_mode_forwards_messages(orch):
    """已处于 Kimi 模式时直接转发"""
    orch._enter_kimi_mode("u1", "proj")
    orch.ai.execute = AsyncMock(return_value=MagicMock(
        stdout="ok", stderr="", exit_code=0
    ))

    out = await orch.handle(IncomingMessage(user_id="u1", text="hello"))
    assert "ok" in out.text


@pytest.mark.anyio
async def test_non_kimi_mode_uses_agent(orch):
    """非 Kimi 模式交给 Agent 处理"""
    mock_agent = MagicMock()
    mock_agent.run = AsyncMock(return_value=MagicMock(text="正常回复"))
    mock_monitor = MagicMock()
    mock_monitor.check_agent.return_value = MagicMock(warning_triggered=False)
    orch._get_or_create_agent = MagicMock(return_value=(mock_agent, mock_monitor))

    out = await orch.handle(IncomingMessage(user_id="u1", text="你好"))
    assert out.text == "正常回复"


@pytest.mark.anyio
async def test_context_warning_appended(orch):
    """上下文预警附加到回复"""
    mock_agent = MagicMock()
    mock_agent.run = AsyncMock(return_value=MagicMock(text="正常回复"))
    mock_monitor = MagicMock()
    status = MagicMock()
    status.warning_triggered = True
    mock_monitor.check_agent.return_value = status
    mock_monitor.get_agent_warning.return_value = "预警：上下文使用率 85%"
    orch._get_or_create_agent = MagicMock(return_value=(mock_agent, mock_monitor))

    out = await orch.handle(IncomingMessage(user_id="u1", text="你好"))
    assert "预警：上下文使用率 85%" in out.text
    assert "正常回复" in out.text


@pytest.mark.anyio
async def test_agent_error_handled(orch):
    """Agent 异常被捕获"""
    mock_agent = MagicMock()
    mock_agent.run = AsyncMock(side_effect=Exception("LLM 错误"))
    mock_monitor = MagicMock()
    mock_monitor.check_agent.return_value = MagicMock(warning_triggered=False)
    orch._get_or_create_agent = MagicMock(return_value=(mock_agent, mock_monitor))

    out = await orch.handle(IncomingMessage(user_id="u1", text="你好"))
    assert "Agent 处理失败" in out.text


@pytest.mark.anyio
async def test_kimi_mode_exit(orch):
    """Kimi 模式强制退出"""
    orch._enter_kimi_mode("u1", "proj")
    out = await orch.handle(IncomingMessage(user_id="u1", text="退出kimi code"))
    assert "已退出" in out.text
    assert not orch._is_kimi_mode("u1")


@pytest.mark.anyio
async def test_kimi_mode_ambiguous_exit_requires_confirmation(orch):
    """Kimi 模式模糊退出需要确认"""
    orch._enter_kimi_mode("u1", "proj")
    out = await orch.handle(IncomingMessage(user_id="u1", text="退出"))
    assert "回复「确认」退出" in out.text
    assert orch._is_kimi_mode("u1")

    out = await orch.handle(IncomingMessage(user_id="u1", text="确认"))
    assert "已退出" in out.text
    assert not orch._is_kimi_mode("u1")


@pytest.mark.anyio
async def test_enter_kimi_mode_prompts_help_command(orch):
    """进入 Kimi 模式时提示使用 kimi指令（Agent 已设置 pending）"""
    mock_agent = MagicMock()
    mock_agent.run = AsyncMock(return_value=MagicMock(text="准备进入"))
    mock_monitor = MagicMock()
    mock_monitor.check_agent.return_value = MagicMock(warning_triggered=False)
    orch._get_or_create_agent = MagicMock(return_value=(mock_agent, mock_monitor))

    orch.state.set_pending_kimi_enter("u1", "proj")
    out = await orch.handle(IncomingMessage(user_id="u1", text="ok"))
    assert "已进入 Kimi 直连模式" in out.text
    assert "kimi指令" in out.text


@pytest.mark.anyio
async def test_direct_kimi_request_with_project_bypasses_agent(orch, tmp_path):
    """直连 Kimi 且文本中包含项目名时，绕过 Agent 直接进入"""
    orch.cfg.security.workspace = str(tmp_path)
    (tmp_path / "AgentGuard").mkdir()

    out = await orch.handle(IncomingMessage(user_id="u1", text="直连kimi AgentGuard"))
    assert "已进入 Kimi 直连模式" in out.text
    assert "AgentGuard" in out.text
    assert orch._is_kimi_mode("u1")


@pytest.mark.anyio
async def test_direct_kimi_request_without_project_lists_all(orch, tmp_path):
    """直连 Kimi 但未指定项目时，Orchestrator 直接列出完整项目列表"""
    orch.cfg.security.workspace = str(tmp_path)
    (tmp_path / "proj1").mkdir()
    (tmp_path / "proj2").mkdir()

    out = await orch.handle(IncomingMessage(user_id="u1", text="直连kimi"))
    assert "workspace 下全部可选项目如下" in out.text
    assert "1. proj1" in out.text
    assert "2. proj2" in out.text
    assert "u1" in orch._kimi_pending_project


@pytest.mark.anyio
async def test_enter_kimi_mode_without_project_asks_full_list(orch):
    """未指定项目时，Agent 要求选择项目，Orchestrator 列出完整项目列表"""
    from src.agent.memory import ConversationMemory

    # 构造 Agent memory：用户要求直连，Agent 调用 enter_kimi_mode 但未传 project
    memory = ConversationMemory()
    memory.add_user("直连kimi")
    memory.add_assistant(
        "",
        tool_calls=[
            {
                "id": "t1",
                "function": {"name": "enter_kimi_mode", "arguments": "{}"},
            }
        ],
    )
    memory.add_tool_result("t1", "enter_kimi_mode", "__NEED_PROJECT_CHOICE__")

    mock_agent = MagicMock()
    mock_agent.run = AsyncMock(return_value=MagicMock(text="系统列出了..."))
    mock_agent.memory = memory
    mock_monitor = MagicMock()
    mock_monitor.check_agent.return_value = MagicMock(warning_triggered=False)
    orch._get_or_create_agent = MagicMock(return_value=(mock_agent, mock_monitor))

    orch._ask_kimi_project = MagicMock(return_value=OutgoingMessage(
        user_id="u1", text="完整项目列表：\n1. proj1\n2. proj2"
    ))

    out = await orch.handle(IncomingMessage(user_id="u1", text="直连kimi"))
    orch._ask_kimi_project.assert_called_once_with("u1")
    assert "完整项目列表" in out.text
    assert "proj1" in out.text
    assert "proj2" in out.text


@pytest.mark.anyio
async def test_pending_project_choice_resolves_by_number(orch):
    """用户回复项目序号后进入 Kimi 模式"""
    orch._kimi_pending_project.add("u1")
    orch._kimi_project_choices["u1"] = ["proj1", "proj2"]

    out = await orch.handle(IncomingMessage(user_id="u1", text="1"))
    assert "已进入 Kimi 直连模式" in out.text
    assert "proj1" in out.text
    assert orch._is_kimi_mode("u1")


@pytest.mark.anyio
async def test_pending_project_choice_resolves_by_name(orch):
    """用户回复项目名后进入 Kimi 模式"""
    orch._kimi_pending_project.add("u1")
    orch._kimi_project_choices["u1"] = ["proj1", "proj2"]

    out = await orch.handle(IncomingMessage(user_id="u1", text="proj2"))
    assert "已进入 Kimi 直连模式" in out.text
    assert "proj2" in out.text
    assert orch._is_kimi_mode("u1")


@pytest.mark.anyio
async def test_kimi_mode_help_command(orch):
    """Kimi 模式下发送 kimi指令 返回帮助文本"""
    orch._enter_kimi_mode("u1", "proj")
    out = await orch.handle(IncomingMessage(user_id="u1", text="kimi指令"))
    assert "kimi指令" in out.text
    assert "新建会话" in out.text
    assert "思考模式" in out.text
    assert "计划模式" in out.text


@pytest.mark.anyio
async def test_kimi_mode_plan_toggle(orch):
    """动态切换计划模式后会话标志生效"""
    orch._enter_kimi_mode("u1", "proj")
    out = await orch.handle(IncomingMessage(user_id="u1", text="开启计划模式"))
    assert "计划模式：开启" in out.text

    session = orch.state.get_kimi_session("u1")
    assert session.plan_mode is True


@pytest.mark.anyio
async def test_kimi_mode_forward_uses_mode_flags(orch):
    """转发普通消息时使用当前会话的模式标志"""
    orch._enter_kimi_mode("u1", "proj")
    session = orch.state.get_kimi_session("u1")
    session.plan_mode = True
    session.auto_mode = True

    orch._execute_kimi_prompt = AsyncMock(
        return_value=MagicMock(stdout="ok", stderr="", exit_code=0, session_id=None)
    )

    await orch.handle(IncomingMessage(user_id="u1", text="hello"))

    call_kwargs = orch._execute_kimi_prompt.call_args.kwargs
    assert call_kwargs["session"] is session
    assert call_kwargs["session"].plan_mode is True
    assert call_kwargs["session"].auto_mode is True
