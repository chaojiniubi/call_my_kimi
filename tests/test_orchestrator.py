import pytest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

from src.core.orchestrator import AgentOrchestrator
from src.models.message import IncomingMessage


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
    adapter = MagicMock()
    ai = MagicMock()
    return AgentOrchestrator(cfg, adapter, ai=ai)


@pytest.mark.anyio
async def test_kimi_mode_ambiguous_exit(orch):
    orch._enter_kimi_mode("u1", "call_my_kimi")
    out = await orch._handle_kimi_mode("u1", IncomingMessage(user_id="u1", text="退出"))
    assert "回复「确认」退出" in out.text
    assert "u1" in orch._kimi_pending_exit


@pytest.mark.anyio
async def test_kimi_mode_confirm_exit(orch):
    orch._enter_kimi_mode("u1", "call_my_kimi")
    await orch._handle_kimi_mode("u1", IncomingMessage(user_id="u1", text="退出"))
    out = await orch._handle_kimi_mode("u1", IncomingMessage(user_id="u1", text="确认"))
    assert "已退出" in out.text
    assert orch._is_kimi_mode("u1") is False


@pytest.mark.anyio
async def test_kimi_mode_cancel_exit(orch):
    orch._enter_kimi_mode("u1", "call_my_kimi")
    await orch._handle_kimi_mode("u1", IncomingMessage(user_id="u1", text="退出"))
    out = await orch._handle_kimi_mode("u1", IncomingMessage(user_id="u1", text="取消"))
    assert "继续" in out.text
    assert orch._is_kimi_mode("u1") is True


@pytest.mark.anyio
async def test_kimi_mode_normal_message(orch):
    orch._enter_kimi_mode("u1", "call_my_kimi")
    orch.ai.execute = AsyncMock(return_value=MagicMock(
        stdout="hello", stderr="", exit_code=0
    ))
    out = await orch._handle_kimi_mode("u1", IncomingMessage(user_id="u1", text="帮我改一下"))
    assert "hello" in out.text
    orch.ai.execute.assert_awaited_once()
    orch._enter_kimi_mode("u1", "call_my_kimi")
    assert orch._is_kimi_mode("u1") is True

@pytest.mark.anyio
async def test_handle_enters_kimi_mode_flow(orch):
    orch.llm.ask = MagicMock(return_value="true")

    out = await orch.handle(IncomingMessage(user_id="u1", text="我要直接跟 kimi 说"))
    assert "请选择你要操作的 workspace 项目" in out.text
    assert "u1" in orch._kimi_pending_project


@pytest.mark.anyio
async def test_ask_kimi_project_lists_directories(orch, tmp_path):
    cfg = orch.cfg
    cfg.security.workspace = str(tmp_path)
    (tmp_path / "proj_a").mkdir()
    (tmp_path / "proj_b").mkdir()

    out = orch._ask_kimi_project("u1")
    assert "1. proj_a" in out.text
    assert "2. proj_b" in out.text
    assert "u1" in orch._kimi_pending_project
    assert orch._kimi_project_choices["u1"] == ["proj_a", "proj_b"]


@pytest.mark.anyio
async def test_handle_pending_project_by_number(orch, tmp_path):
    cfg = orch.cfg
    cfg.security.workspace = str(tmp_path)
    (tmp_path / "proj_a").mkdir()
    (tmp_path / "proj_b").mkdir()

    orch._ask_kimi_project("u1")
    out = await orch.handle(IncomingMessage(user_id="u1", text="2"))
    assert "已进入 Kimi 直连模式" in out.text
    assert orch._is_kimi_mode("u1") is True
    session = orch.state.get_kimi_session("u1")
    assert session.project == "proj_b"


@pytest.mark.anyio
async def test_handle_pending_project_by_chinese_ordinal(orch, tmp_path):
    cfg = orch.cfg
    cfg.security.workspace = str(tmp_path)
    (tmp_path / "proj_a").mkdir()
    (tmp_path / "proj_b").mkdir()

    orch._ask_kimi_project("u1")
    out = await orch.handle(IncomingMessage(user_id="u1", text="第一个"))
    assert "已进入 Kimi 直连模式" in out.text
    assert orch._is_kimi_mode("u1") is True
    session = orch.state.get_kimi_session("u1")
    assert session.project == "proj_a"


@pytest.mark.anyio
async def test_handle_enters_kimi_mode_false(orch):
    orch.llm.ask = MagicMock(return_value="false")
    orch._get_or_create_agent = MagicMock()
    orch._get_or_create_agent.return_value.run = AsyncMock(
        return_value=MagicMock(text="正常回复")
    )

    out = await orch.handle(IncomingMessage(user_id="u1", text="你好"))
    assert out.text == "正常回复"
    assert "u1" not in orch._kimi_pending_project


@pytest.mark.anyio
async def test_handle_enters_kimi_mode_exception(orch):
    orch.llm.ask = MagicMock(side_effect=Exception("LLM error"))
    orch._get_or_create_agent = MagicMock()
    orch._get_or_create_agent.return_value.run = AsyncMock(
        return_value=MagicMock(text="正常回复")
    )

    out = await orch.handle(IncomingMessage(user_id="u1", text="你好"))
    assert out.text == "正常回复"
    assert "u1" not in orch._kimi_pending_project


@pytest.mark.anyio
async def test_handle_invalid_project(orch):
    orch._kimi_pending_project.add("u1")
    out = await orch.handle(IncomingMessage(user_id="u1", text="../etc"))
    assert "不合法" in out.text
    assert "u1" in orch._kimi_pending_project


@pytest.mark.anyio
async def test_handle_valid_project(orch, tmp_path):
    cfg = orch.cfg
    cfg.security.workspace = str(tmp_path)
    (tmp_path / "call_my_kimi").mkdir()

    orch._kimi_pending_project.add("u1")
    out = await orch.handle(IncomingMessage(user_id="u1", text="call_my_kimi"))
    assert "已进入 Kimi 直连模式" in out.text
    assert orch._is_kimi_mode("u1") is True


@pytest.mark.anyio
async def test_kimi_mode_message_forwarding(orch):
    orch._enter_kimi_mode("u1", "call_my_kimi")
    orch.ai.execute = AsyncMock(return_value=MagicMock(
        stdout="已修改 README", stderr="", exit_code=0
    ))

    out = await orch._handle_kimi_mode("u1", IncomingMessage(user_id="u1", text="帮我改一下 README"))
    assert "已修改 README" in out.text
    orch.ai.execute.assert_awaited_once()


@pytest.mark.anyio
async def test_kimi_mode_memory_isolation(orch):
    orch._enter_kimi_mode("u1", "call_my_kimi")
    orch.ai.execute = AsyncMock(return_value=MagicMock(
        stdout="ok", stderr="", exit_code=0
    ))

    agent = orch._get_or_create_agent("u1")
    before = len(agent.memory.messages)
    await orch._handle_kimi_mode("u1", IncomingMessage(user_id="u1", text="hello kimi"))
    after = len(agent.memory.messages)
    assert before == after


@pytest.mark.anyio
async def test_kimi_mode_image_prompt(orch, tmp_path):
    """直连模式下图片路径应拼入 prompt"""
    from src.adapters.kimi_code import KimiCodeAdapter

    cfg = orch.cfg
    cfg.security.workspace = str(tmp_path)
    orch._enter_kimi_mode("u1", "call_my_kimi")
    orch.ai = KimiCodeAdapter("kimi")
    orch.ai.execute_prompt = AsyncMock(return_value=MagicMock(
        stdout="ok", stderr="", exit_code=0
    ))

    image_path = tmp_path / "temp_file" / "u1" / "test.png"
    image_path.parent.mkdir(parents=True)
    image_path.write_text("fake")

    msg = IncomingMessage(
        user_id="u1",
        text="分析这张图",
        image_paths=[str(image_path)],
    )
    out = await orch._handle_kimi_mode("u1", msg)
    assert "ok" in out.text
    orch.ai.execute_prompt.assert_awaited_once()
    prompt = orch.ai.execute_prompt.call_args[0][1]
    assert "分析这张图" in prompt
    assert "@" in prompt
    assert "test.png" in prompt


@pytest.mark.anyio
async def test_kimi_mode_cleanup_on_exit(orch, tmp_path):
    """退出直连模式时应清理用户临时目录"""
    cfg = orch.cfg
    cfg.security.workspace = str(tmp_path)
    temp_dir = tmp_path / "temp_file" / "u1"
    temp_dir.mkdir(parents=True)
    (temp_dir / "img.png").write_text("fake")

    orch._enter_kimi_mode("u1", "call_my_kimi")
    orch.ai.execute_prompt = AsyncMock(return_value=MagicMock(
        stdout="ok", stderr="", exit_code=0
    ))
    await orch._handle_kimi_mode("u1", IncomingMessage(user_id="u1", text="退出kimi code"))
    assert not orch._is_kimi_mode("u1")
    assert not temp_dir.exists()

