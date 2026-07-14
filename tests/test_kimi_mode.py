"""测试 EnterKimiModeTool"""

import pytest
from unittest.mock import MagicMock

from src.i18n import load_catalog
from src.tools.kimi_mode import EnterKimiModeTool


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def tool(tmp_path):
    state = MagicMock()
    return EnterKimiModeTool(
        state,
        workspace=str(tmp_path),
        catalog=load_catalog("zh"),
    )


@pytest.mark.anyio
async def test_enter_kimi_mode_with_project(tool):
    """传入项目名时标记待进入"""
    (tool.workspace / "call_my_kimi").mkdir()
    result = await tool.execute(user_id="u1", project="call_my_kimi")
    tool.state.set_pending_kimi_enter.assert_called_once_with("u1", "call_my_kimi")
    assert "准备进入" in result


@pytest.mark.anyio
async def test_enter_kimi_mode_without_project_needs_choice(tool):
    """未传入项目名时返回选择标记"""
    result = await tool.execute(user_id="u1")
    assert "__NEED_PROJECT_CHOICE__" in result
    tool.state.set_pending_kimi_enter.assert_not_called()
