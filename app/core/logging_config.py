"""
Production logging configuration.

Provides console and rotating file handlers with structured formatting.
"""

import logging
import sys
from logging.handlers import RotatingFileHandler
from typing import Optional

from app.config.app_config import AppConfig, get_app_config
from app.utils.paths import get_logs_dir


LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s (%(filename)s:%(lineno)d) — %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def setup_logging(config: Optional[AppConfig] = None) -> None:
    """
    Configure application-wide logging.

    Args:
        config: Optional AppConfig override (defaults to global singleton).
    """
    config = config or get_app_config()
    level = getattr(logging, config.log_level, logging.INFO)

    root = logging.getLogger()
    root.setLevel(level)

    # Remove existing handlers to avoid duplicates on re-init
    root.handlers.clear()

    console = logging.StreamHandler(sys.stdout)
    console.setLevel(level)
    console.setFormatter(logging.Formatter(LOG_FORMAT, datefmt=LOG_DATE_FORMAT))
    root.addHandler(console)

    if config.log_to_file:
        log_dir = get_logs_dir()
        log_file = log_dir / "expenseiq.log"
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=config.log_file_max_bytes,
            backupCount=config.log_file_backup_count,
            encoding="utf-8",
        )
        file_handler.setLevel(level)
        file_handler.setFormatter(logging.Formatter(LOG_FORMAT, datefmt=LOG_DATE_FORMAT))
        root.addHandler(file_handler)

    # Quiet noisy third-party loggers in production
    if config.is_production:
        logging.getLogger("matplotlib").setLevel(logging.WARNING)
        logging.getLogger("PIL").setLevel(logging.WARNING)
        logging.getLogger("httpx").setLevel(logging.WARNING)

    logging.getLogger(__name__).info(
        "Logging initialized — level=%s, file=%s, env=%s",
        config.log_level,
        config.log_to_file,
        config.environment,
    )
