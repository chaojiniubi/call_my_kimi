"""测试平台适配器基类

验证：
- PlatformAdapter 无法被直接实例化（抽象类）
- 未实现抽象方法的子类也无法实例化
"""

import pytest

from src.adapters.base import PlatformAdapter


def test_cannot_instantiate():
    """PlatformAdapter 是抽象类，直接实例化应抛出 TypeError"""
    with pytest.raises(TypeError):
        PlatformAdapter()


def test_subclass_missing_methods_cannot_instantiate():
    """未实现全部抽象方法的子类也无法实例化"""

    class IncompleteAdapter(PlatformAdapter):
        pass

    with pytest.raises(TypeError) as exc_info:
        IncompleteAdapter()

    assert "abstract" in str(exc_info.value).lower()


def test_complete_subclass_can_instantiate():
    """实现全部抽象方法的子类可以正常实例化"""

    class DummyAdapter(PlatformAdapter):
        async def start(self, handler) -> None:
            pass

        async def send(self, msg) -> None:
            pass

    adapter = DummyAdapter()
    assert isinstance(adapter, PlatformAdapter)
