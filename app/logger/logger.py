import os
import sys
import uuid
from loguru import logger
from datetime import datetime

LOG_DIR = "logs"
os.makedirs(LOG_DIR, exist_ok=True)


def setup_logger():
    logger.remove()

    # 控制台输出
    logger.add(
        sys.stdout,
        level="INFO",
        serialize=True  # JSON格式
    )

    # 文件输出
    logger.add(
        f"{LOG_DIR}/app.log",
        level="INFO",
        rotation="10 MB",
        retention="7 days",
        serialize=True
    )


def get_trace_id():
    return str(uuid.uuid4())


def log_info(message: str, **kwargs):
    logger.bind(**kwargs).info(message)


def log_error(message: str, **kwargs):
    logger.bind(**kwargs).error(message)


# 初始化日志
setup_logger()