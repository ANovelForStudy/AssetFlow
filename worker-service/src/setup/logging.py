"""Readable local logs and structured service logs for collectors."""

import logging
import os
import sys
from typing import TYPE_CHECKING, override

from loguru import logger
from opentelemetry import trace

if TYPE_CHECKING:
    from loguru import Record


def correlate(record: "Record") -> None:
    """Attach the active trace identifiers without adding request data."""
    context = trace.get_current_span().get_span_context()
    record["extra"]["trace_id"] = (
        format(context.trace_id, "032x") if context.is_valid else None
    )
    record["extra"]["span_id"] = (
        format(context.span_id, "016x") if context.is_valid else None
    )


class InterceptHandler(logging.Handler):
    """Route standard-library and framework records through the service logger."""

    @override
    def emit(self, record: logging.LogRecord) -> None:
        level: str | int
        try:
            level = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno
        logger.opt(exception=record.exc_info).log(level, record.getMessage())


def configure_logging() -> None:
    """Configure one service sink without logging local variables or secret values."""
    logger.remove()
    logger.configure(extra={"service": "worker-service"}, patcher=correlate)
    logger.add(
        sys.stdout,
        serialize=os.getenv("LOG_FORMAT", "json") == "json",
        level=os.getenv("LOG_LEVEL", "INFO"),
        backtrace=False,
        diagnose=False,
        format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level} | {extra[service]} | {message}",
    )
    logging.basicConfig(handlers=[InterceptHandler()], level=logging.INFO, force=True)
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access", "litestar", "httpx"):
        standard_logger = logging.getLogger(name)
        standard_logger.handlers.clear()
        standard_logger.propagate = True
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.access").disabled = True
