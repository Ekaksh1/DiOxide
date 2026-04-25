"""
Configuration Management for AI DJ Backend

Centralizes all settings, paths, and environment variables.
Supports development, testing, and production environments.

Usage:
    from config import Config
    
    # In your application
    config = Config()
    print(config.UPLOAD_FOLDER)
    print(config.MAX_AUDIO_LENGTH)
"""

import os
import logging
import logging.handlers
from pathlib import Path
from typing import Optional

try:
    from dotenv import load_dotenv as _load_dotenv_impl
    load_dotenv = _load_dotenv_impl
except ImportError:
    # Graceful fallback if python-dotenv not installed
    def load_dotenv(dotenv_path: Optional[str] = None) -> bool:  # pylint: disable=unused-argument
        """Stub function if dotenv not available."""
        return False


class Config:
    """Base configuration class with all shared settings."""

    def __init__(self, env: Optional[str] = None):
        """
        Initialize configuration.

        Args:
            env: Environment name ('development', 'testing', 'production').
                 If None, loaded from FLASK_ENV or defaults to 'development'.
        """
        # Load environment variables from .env file
        load_dotenv()

        # Determine environment
        self.environment = env or os.getenv('FLASK_ENV', 'development')

        # Project root and paths
        self.project_root = Path(__file__).parent.parent
        self.backend_dir = Path(__file__).parent
        self.data_dir = self.project_root / 'data'
        self.frontend_dir = self.project_root / 'frontend'
        self.tests_dir = self.project_root / 'tests'
        self.docs_dir = self.project_root / 'docs'

        # Data paths
        self.upload_folder = self.data_dir / 'ai_dj_mixes'
        self.temp_folder = self.data_dir / 'temp_audio'
        self.models_dir = self.data_dir / 'models'
        self.trained_models_dir = self.models_dir / 'trained_models'
        self.logs_dir = self.backend_dir / 'logs'

        # Create directories if they don't exist
        self._ensure_directories()

        # Flask configuration
        self.flask_host = os.getenv('FLASK_HOST', '0.0.0.0')
        self.flask_port = int(os.getenv('FLASK_PORT', '5000'))
        self.flask_debug = self.environment == 'development'
        self.testing = self.environment == 'testing'

        # Audio processing settings
        self.sample_rate = int(os.getenv('SAMPLE_RATE', '44100'))
        self.max_audio_length = int(os.getenv('MAX_AUDIO_LENGTH', '300'))  # 5 minutes
        self.chunk_size = int(os.getenv('CHUNK_SIZE', '8192'))

        # ML Model settings
        self.use_ml_model = os.getenv('USE_ML_MODEL', 'true').lower() == 'true'
        self.model_confidence_threshold = float(
            os.getenv('MODEL_CONFIDENCE_THRESHOLD', '0.7')
        )

        # CORS settings
        self.cors_origins = os.getenv('CORS_ORIGINS', 'http://localhost:5173,http://localhost:3000')

        # Logging configuration
        self.log_level = os.getenv('LOG_LEVEL', 'INFO')
        self.log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'

        # Database settings (for future use)
        self.database_url = os.getenv('DATABASE_URL', None)

        # Server settings
        self.max_content_length = 100 * 1024 * 1024  # 100MB max request size
        self.request_timeout = int(os.getenv('REQUEST_TIMEOUT', '30'))
        self.background_worker_count = int(os.getenv('BACKGROUND_WORKER_COUNT', '2'))
        self.task_queue_size = int(os.getenv('TASK_QUEUE_SIZE', '8'))
        self.task_result_ttl_seconds = int(os.getenv('TASK_RESULT_TTL_SECONDS', '3600'))

    def _ensure_directories(self) -> None:
        """Create necessary directories if they don't exist."""
        directories = [
            self.upload_folder,
            self.temp_folder,
            self.models_dir,
            self.logs_dir,
        ]
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)

    def get_logger(self, name: str) -> logging.Logger:
        """
        Get configured logger instance with rotating file handlers.

        Args:
            name: Logger name (typically __name__).

        Returns:
            Configured logger instance with file rotation and console output.
        """
        logger_obj = logging.getLogger(name)

        # Only configure if handlers not already set
        if logger_obj.handlers:
            return logger_obj

        logger_obj.setLevel(getattr(logging, self.log_level))

        # Rotating file handler (rotates at 10MB, keeps 5 backups)
        log_file = self.logs_dir / f'{name.replace(".", "_")}.log'
        file_handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=10 * 1024 * 1024,  # 10 MB
            backupCount=5,
            encoding='utf-8'
        )
        file_handler.setLevel(getattr(logging, self.log_level))
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_formatter)
        logger_obj.addHandler(file_handler)

        # Console handler (only in development)
        if self.flask_debug:
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.INFO)
            console_formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
            console_handler.setFormatter(console_formatter)
            logger_obj.addHandler(console_handler)

        return logger_obj

    @property
    def model_path(self) -> Path:
        """Path to transition model file."""
        return self.trained_models_dir / 'transition_model.joblib'

    @property
    def scaler_path(self) -> Path:
        """Path to transition model scaler file."""
        return self.trained_models_dir / 'transition_scaler.joblib'

    @property
    def metadata_path(self) -> Path:
        """Path to training metadata JSON file."""
        return self.trained_models_dir / 'training_metadata.json'

    def __repr__(self) -> str:
        """String representation of config."""
        return f"<Config environment={self.environment} flask_port={self.flask_port}>"


# Configuration singleton holder
_config_instance: Optional[Config] = None


def get_config(env: Optional[str] = None) -> Config:
    """
    Get or create configuration instance.

    Args:
        env: Environment name. If provided, creates new instance.

    Returns:
        Configuration instance.
    """
    # pylint: disable=global-statement
    # Using global is acceptable here for singleton pattern
    global _config_instance  # noqa: PLW0603
    if _config_instance is None or env is not None:
        _config_instance = Config(env)
    return _config_instance


# Convenience functions
def get_current_config() -> Config:
    """Get current configuration instance."""
    return get_config()


def logger(name: str) -> logging.Logger:
    """Get configured logger for module."""
    return get_current_config().get_logger(name)
