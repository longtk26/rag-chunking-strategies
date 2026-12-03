"""Structured logging: key=value pairs by default, JSON lines with LOG_JSON=true.

from src.configs.logger import get_logger
log = get_logger(__name__)
log.info("eval finished", extra={"run_id": 3, "recall": 0.82})
"""

import json
import logging
import sys

from src.configs.config import config

_RESERVED = set(logging.LogRecord("", 0, "", 0, "", (), None).__dict__) | {"message", "asctime"}


class _Formatter(logging.Formatter):
    def __init__(self, as_json: bool):
        super().__init__()
        self.as_json = as_json

    def format(self, record: logging.LogRecord) -> str:
        fields = {k: v for k, v in record.__dict__.items() if k not in _RESERVED}
        base = {
            "time": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
            **fields,
        }
        if record.exc_info:
            base["exc"] = self.formatException(record.exc_info)
        if self.as_json:
            return json.dumps(base, default=str)
        extra = " ".join(f"{k}={v}" for k, v in fields.items())
        line = f"{base['time']} {record.levelname:<7} {record.name}: {base['msg']}"
        line = f"{line} {extra}" if extra else line
        return f"{line}\n{base['exc']}" if record.exc_info else line


def _setup() -> None:
    root = logging.getLogger("rag")
    if root.handlers:
        return
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(_Formatter(config.log_json))
    root.addHandler(handler)
    root.setLevel(config.log_level)
    root.propagate = False


def get_logger(name: str) -> logging.Logger:
    _setup()
    return logging.getLogger(f"rag.{name.removeprefix('src.')}")
