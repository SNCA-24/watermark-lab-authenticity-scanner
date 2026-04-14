"""Logging configuration for watermark lab."""

import logging
from datetime import datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path


def setup_logging(level: str = "INFO", log_dir: str | None = None) -> None:
    """
    Configure application logging.
    
    Args:
        level: Logging level ('DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL')
        log_dir: Optional directory for log files. When omitted, use console-only logging.
    """
    # Console handler (INFO and above)
    console = logging.StreamHandler()
    console.setLevel(logging.INFO)
    console_formatter = logging.Formatter(
        '[%(asctime)s] [%(levelname)s] %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console.setFormatter(console_formatter)
    
    file_formatter = logging.Formatter(
        '[%(asctime)s.%(msecs)03d] [%(levelname)s] [%(module)s.%(funcName)s:%(lineno)d] %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Root logger
    root = logging.getLogger()
    root.setLevel(getattr(logging, level.upper()))
    
    # Remove existing handlers
    root.handlers.clear()
    
    # Add handlers
    root.addHandler(console)

    if log_dir:
        log_path = Path(log_dir)
        log_path.mkdir(exist_ok=True)
        date_str = datetime.now().strftime("%Y%m%d")

        file_handler = RotatingFileHandler(
            log_path / f"watermark_lab_{date_str}.log",
            maxBytes=10 * 1024 * 1024,
            backupCount=30,
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(file_formatter)

        error_handler = RotatingFileHandler(
            log_path / f"errors_{date_str}.log",
            maxBytes=10 * 1024 * 1024,
            backupCount=30,
        )
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(file_formatter)

        root.addHandler(file_handler)
        root.addHandler(error_handler)
    
    # Log startup
    logging.info(f"Logging initialized: level={level}, log_dir={log_dir}")
