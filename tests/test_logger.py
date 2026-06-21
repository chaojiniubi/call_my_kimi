from src.utils.logger import get_logger


def test_get_logger():
    logger = get_logger("test")
    assert logger is not None
