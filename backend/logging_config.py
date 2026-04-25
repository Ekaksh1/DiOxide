"""
Logging Configuration Module
Provides structured logging with file rotation, console output, and configurable levels.
"""

import logging
import logging.handlers
from pathlib import Path


def setup_logging(
    log_dir: Path,
    log_name: str = "app",
    level: str = "INFO",
    console_level: str = "INFO",
    file_level: str = "DEBUG",
) -> logging.Logger:
    """
    Configure structured logging with file rotation and console output.
    
    Args:
        log_dir: Directory for log files
        log_name: Name of the logger (default: 'app')
        level: Root logger level (default: 'INFO')
        console_level: Console handler level (default: 'INFO')
        file_level: File handler level (default: 'DEBUG')
    
    Returns:
        Configured logger instance
    
    Example:
        >>> log_dir = Path('backend/logs')
        >>> logger = setup_logging(log_dir, log_name='ai_dj')
        >>> logger.info('Application started')
        >>> logger.debug('Detailed information for debugging')
    """
    # Ensure log directory exists
    log_dir.mkdir(parents=True, exist_ok=True)

    # Create logger
    logger = logging.getLogger(log_name)
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))

    # Remove existing handlers to avoid duplicates
    logger.handlers.clear()

    # Log file path
    log_file = log_dir / f"{log_name}.log"

    # Console handler (for terminal output)
    console_handler = logging.StreamHandler()
    console_handler.setLevel(getattr(logging, console_level.upper(), logging.INFO))
    console_formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    # Rotating file handler (for persistent storage)
    file_handler = logging.handlers.RotatingFileHandler(
        log_file,
        maxBytes=10 * 1024 * 1024,  # 10 MB
        backupCount=5,  # Keep 5 backup files
    )
    file_handler.setLevel(getattr(logging, file_level.upper(), logging.DEBUG))
    file_formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)

    return logger


def get_logger(name: str) -> logging.Logger:
    """
    Get or create a named logger.
    
    Args:
        name: Logger name (typically __name__ in modules)
    
    Returns:
        Logger instance
    
    Example:
        >>> from logging_config import get_logger
        >>> log = get_logger(__name__)
        >>> log.info('Starting process')
    """
    return logging.getLogger(name)
