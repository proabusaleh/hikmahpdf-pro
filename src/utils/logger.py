"""Application logging - writes to a rotating file in the config dir."""

import logging
import os
from logging.handlers import RotatingFileHandler

from src.utils.helpers import config_dir

_LOGGER = None
_LOG_PATH = None


def log_path() -> str:
    """Return the path of the application log file."""
    global _LOG_PATH
    if _LOG_PATH is None:
        _LOG_PATH = os.path.join(config_dir(), "pdf_studio_pro.log")
    return _LOG_PATH


def setup_logging() -> logging.Logger:
    """Configure a file logger and return it."""
    global _LOGGER
    if _LOGGER is not None:
        return _LOGGER

    path = log_path()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        handler = RotatingFileHandler(
            path, maxBytes=1_000_000, backupCount=3, encoding="utf-8"
        )
    except Exception:
        handler = logging.StreamHandler()

    handler.setFormatter(
        logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
        )
    )

    _LOGGER = logging.getLogger("pdf_studio_pro")
    _LOGGER.setLevel(logging.INFO)
    _LOGGER.addHandler(handler)
    return _LOGGER


def get_logger(name: str = "app") -> logging.Logger:
    """Return a child logger (ensures logging is set up)."""
    return setup_logging().getChild(name)
