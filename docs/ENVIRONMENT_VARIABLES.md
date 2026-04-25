# Environment Variables Configuration

## Overview

The DiOxide AI DJ Backend uses environment variables for configuration management. This allows easy customization between development, testing, and production environments without changing code.

## Quick Start

### 1. Initial Setup

```bash
cd backend

# Copy the example file
cp .env.example .env

# The .env file is now ready with development defaults
python ai_dj_server.py
```

### 2. Key Variables

| Variable | Default | Purpose |
|----------|---------|---------|
| `FLASK_ENV` | `development` | Environment mode (development/testing/production) |
| `FLASK_PORT` | `5000` | Server port |
| `FLASK_HOST` | `0.0.0.0` | Server host (0.0.0.0 = all interfaces) |
| `LOG_LEVEL` | `INFO` | Logging verbosity (DEBUG/INFO/WARNING/ERROR) |
| `MAX_AUDIO_LENGTH` | `300` | Max audio duration in seconds |
| `SAMPLE_RATE` | `44100` | Audio sample rate in Hz |
| `USE_ML_MODEL` | `true` | Enable/disable ML model |
| `CORS_ORIGINS` | `http://localhost:5173,http://localhost:3000` | Allowed frontend URLs |
| `BACKGROUND_WORKER_COUNT` | `2` | Number of in-process audio workers |
| `TASK_QUEUE_SIZE` | `8` | Max queued analysis/mix jobs before 503 responses |
| `TASK_RESULT_TTL_SECONDS` | `3600` | How long completed task metadata and mix files are kept |

## Configuration Modes

### Development (Default)

```bash
# .env file (development defaults)
FLASK_ENV=development
LOG_LEVEL=DEBUG
FLASK_PORT=5000
CORS_ORIGINS=http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173
```

**Features:**
- Debug mode enabled (hot reload disabled for stability)
- Verbose logging to console and files
- Console output shows all operations
- Localhost CORS only

### Production

```bash
FLASK_ENV=production
LOG_LEVEL=WARNING
FLASK_PORT=8000
CORS_ORIGINS=https://yourdomain.com,https://www.yourdomain.com
MAX_CONTENT_LENGTH=104857600  # 100MB
```

**Features:**
- Debug mode disabled
- Only warnings/errors logged
- Logs only to files (no console spam)
- Strict CORS origin checking

### Testing

```bash
FLASK_ENV=testing
LOG_LEVEL=DEBUG
FLASK_PORT=5001
```

**Features:**
- Test-specific configuration
- Verbose logging for test debugging
- Alternative port to avoid conflicts

## How It Works

### 1. Config Module Loads .env

The `config.py` module automatically loads `.env` when imported:

```python
from config import get_config

# Automatically loads .env and returns config instance
config = get_config()

# Access settings
print(config.flask_port)      # 5000
print(config.log_level)       # DEBUG
print(config.environment)     # development
```

### 2. Environment Variables Override Defaults

Priority order (highest to lowest):
1. OS environment variables
2. Values from `.env` file
3. Hardcoded defaults in `config.py`

Example:
```bash
# These override .env settings
export FLASK_PORT=8000
export LOG_LEVEL=DEBUG
python ai_dj_server.py  # Uses 8000 and DEBUG
```

### 3. Log Files

Logs are written to `backend/logs/`:
- `ai_dj_server.log` - Main server logs
- Module-specific logs per module

View logs:
```bash
# Windows
type backend\logs\ai_dj_server.log

# Linux/Mac
tail -f backend/logs/ai_dj_server.log
```

## Security Best Practices

### ✅ DO:
- ✓ Keep `.env` in `.gitignore` (already done)
- ✓ Copy `.env.example` for new environments
- ✓ Use environment variables for secrets
- ✓ Commit `.env.example` with safe defaults
- ✓ Document all variables in `.env.example`

### ❌ DON'T:
- ✗ Commit `.env` to version control
- ✗ Put real secrets in `.env.example`
- ✗ Hardcode credentials in code
- ✗ Share `.env` files with team (use `.env.example` instead)

## Deployment Examples

### Docker
```dockerfile
# In your Dockerfile
COPY backend/.env.example backend/.env
RUN sed -i 's/development/production/g' backend/.env
```

### Heroku
```bash
# Set variables directly
heroku config:set FLASK_ENV=production
heroku config:set FLASK_PORT=5000
```

### AWS Lambda
```python
# AWS Lambda automatically sets env vars
import os
port = os.getenv('FLASK_PORT', '5000')
```

### Local Machine (Windows)
```powershell
# PowerShell
$env:FLASK_ENV="production"
$env:LOG_LEVEL="WARNING"
python ai_dj_server.py
```

### Local Machine (Linux/Mac)
```bash
# Bash
export FLASK_ENV=production
export LOG_LEVEL=WARNING
python ai_dj_server.py
```

## Troubleshooting

### Q: Changes in .env aren't taking effect
**A:** The config is loaded at startup. Restart the server:
```bash
# Stop current process (Ctrl+C)
# Modify .env
python ai_dj_server.py  # Restart
```

### Q: I want to use .env in production
**A:** Create a secure `.env` file on the production server:
```bash
# On production server
cd backend
cp .env.example .env
# Edit .env with production values
python ai_dj_server.py
```

### Q: How do I see what config is loaded?
**A:** Check the server logs:
```bash
# Server outputs:
# "Environment: development"
# "Log level: DEBUG"
# "API will be available at http://0.0.0.0:5000"
```

## File Locations

```
backend/
├── .env              ← Local config (gitignored, not in repo)
├── .env.example      ← Template (committed to repo)
├── config.py         ← Loads .env and provides config object
├── logs/
│   └── *.log         ← Generated log files
└── requirements_ai_dj.txt
    └── python-dotenv==1.0.0
```

## Next Steps

- ✅ `.env.example` - Created with all variables documented
- ✅ `.env` - Created with development defaults
- ✅ `config.py` - Automatically loads `.env`
- ✅ `ai_dj_server.py` - Uses config values
- 🔄 Ready to deploy with different .env files per environment
