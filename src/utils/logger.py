import sys

from loguru import logger


def get_logger(name: str):
    return logger.bind(name=name)


logger.remove()
logger.add(sys.stderr, level="INFO")
logger.add("logs/app.log", rotation="1 day", retention="7 days")
