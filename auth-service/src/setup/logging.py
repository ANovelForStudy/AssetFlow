"""Readable development logs or structured JSON for log collectors."""

import logging
import os
import sys
from typing import override

from loguru import logger


class InterceptHandler(logging.Handler):
    """Forward standard-library log records to the structured service sink."""

    @override
    def emit(self, record: logging.LogRecord) -> None:
        level: str | int
        try:
            level = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno
        logger.opt(exception=record.exc_info).log(level, record.getMessage())


def configure_logging() -> None:
    logger.remove()
    logger.configure(extra={"service": "auth-service"})
    logger.add(
        sys.stdout,
        serialize=os.getenv("LOG_FORMAT", "json") == "json",
        level=os.getenv("LOG_LEVEL", "INFO"),
        backtrace=False,
        diagnose=False,
        format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level} | {extra[service]} | {message}",
    )
    logging.basicConfig(handlers=[InterceptHandler()], level=logging.INFO, force=True)
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access", "httpx"):
        standard_logger = logging.getLogger(name)
        standard_logger.handlers.clear()
        standard_logger.propagate = True
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.access").disabled = True
