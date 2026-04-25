#!/usr/bin/env python3
"""
Environment Variables Quick Reference

Simple script to display and validate current environment configuration.
Useful for debugging configuration issues and verifying setup.

Usage:
    python check_config.py
    python check_config.py --validate
"""
# pylint: disable=import-error,no-name-in-module

import sys
from pathlib import Path
from typing import Any, Dict
from dotenv import load_dotenv

# Add project root to path so package imports resolve
project_root = Path(__file__).resolve().parent.parent
backend_dir = project_root / 'backend'
sys.path.insert(0, str(project_root))

# Load .env from backend directory
load_dotenv(backend_dir / '.env')

from backend.config import get_config  # pylint: disable=wrong-import-position


def print_env_config():
    """Display current environment configuration in formatted table."""
    try:
        config = get_config()
    except (OSError, ValueError, KeyError) as e:
        print(f"\n✗ Error loading configuration: {e}\n")
        return False

    print("\n" + "=" * 70)
    print(" " * 15 + "ENVIRONMENT CONFIGURATION")
    print("=" * 70)

    sections: Dict[str, Dict[str, Any]] = {
        "Flask Settings": {
            "Environment": config.environment,
            "Host": config.flask_host,
            "Port": config.flask_port,
            "Debug Mode": config.flask_debug,
        },
        "Audio Processing": {
            "Sample Rate": f"{config.sample_rate} Hz",
            "Max Audio Length": f"{config.max_audio_length}s",
            "Chunk Size": f"{config.chunk_size} bytes",
        },
        "ML Model": {
            "Enabled": config.use_ml_model,
            "Confidence Threshold": config.model_confidence_threshold,
        },
        "Logging": {
            "Log Level": config.log_level,
            "Log Directory": config.logs_dir,
        },
        "API Settings": {
            "CORS Origins": config.cors_origins,
            "Request Timeout": f"{config.request_timeout}s",
            "Max Content Length": f"{config.max_content_length / 1024 / 1024:.0f}MB",
        },
        "Directories": {
            "Project Root": config.project_root,
            "Data Directory": config.data_dir,
            "Upload Folder": config.upload_folder,
            "Temp Folder": config.temp_folder,
            "Models Directory": config.models_dir,
        },
    }

    for section, settings in sections.items():
        print(f"\n{section}:")
        print("-" * 70)
        for key, value in settings.items():
            print(f"  {key:<25} {str(value):<40}")

    print("\n" + "=" * 70)
    print("✓ Configuration loaded successfully")
    print("=" * 70 + "\n")
    return True


def validate_config():
    """Validate critical configuration settings."""
    try:
        config = get_config()
    except (OSError, ValueError, KeyError) as e:
        print(f"✗ Configuration validation failed: {e}")
        return False

    issues = []

    # Validate required directories exist
    directories = [
        config.project_root,
        config.data_dir,
        config.logs_dir,
    ]

    for directory in directories:
        if not Path(directory).exists():
            issues.append(f"Directory not found: {directory}")

    # Validate port range
    if not 1 <= config.flask_port <= 65535:
        issues.append(f"Invalid port: {config.flask_port}")

    # Validate sample rate
    if config.sample_rate < 8000 or config.sample_rate > 48000:
        issues.append(f"Unusual sample rate: {config.sample_rate} Hz")

    # Validate timeouts
    if config.request_timeout < 1:
        issues.append(f"Request timeout too low: {config.request_timeout}s")

    if issues:
        print("\n⚠ Configuration Issues Found:")
        print("-" * 70)
        for issue in issues:
            print(f"  • {issue}")
        print()
        return False

    print("\n✓ All validation checks passed!")
    print()
    return True


def main():
    """Main entry point."""
    validate = "--validate" in sys.argv

    if not print_env_config():
        return 1

    if validate:
        if not validate_config():
            return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
