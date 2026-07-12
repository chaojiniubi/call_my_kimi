"""测试 EnterKimiModeTool"""

import pytest
from unittest.mock import MagicMock

from src.tools.kimi_mode import EnterKimiModeTool


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_enter_kimi_mode_with_project():
    """传入项目名时标记待进入"""
    state = MagicMock()
    tool = EnterKimiModeTool(state)
    result = await tool.execute(user_id="u1", project="call_my_kimi")
    state.set_pending_kimi_enter.assert_called_once_with("u1", "call_my_kimi")
    assert "准备进入" in result


@pytest.mark.anyio
async def test_enter_kimi_mode_without_project_needs_choice():
    """未传入项目名时返回选择标记"""
    state = MagicMock()
    tool = EnterKimiModeTool(state)
    result = await tool.execute(user_id="u1")
    assert "__NEED_PROJECT_CHOICE__" in result
    state.set_pending_kimi_enter.assert_not_called()
