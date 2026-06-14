"""Core application infrastructure."""

from app.core.logging_config import setup_logging
from app.core.error_handler import install_global_error_handler

__all__ = ["setup_logging", "install_global_error_handler"]
