# Logging & Error Handling 📋

Professional structured logging system with file rotation, console output, and production debugging capabilities.

## Quick Start

Logs are automatically configured through `config.py`. Access the logger in any module:

```python
from config import get_config

config = get_config()
log = config.get_logger(__name__)

# Use the logger
log.info("Application started")
log.warning("Warning message")
log.error("Error occurred", exc_info=True)
log.debug("Debug details for development")
```

## Log Levels

Configure via `.env` file (`LOG_LEVEL` variable):

| Level | Usage | Example |
|-------|-------|---------|
| **DEBUG** | Development, detailed debugging | Variable values, loop iterations |
| **INFO** | General information | "Server started on port 5000", "Processing audio file" |
| **WARNING** | Warning conditions | "File not found, using default", "Memory usage high" |
| **ERROR** | Error events, stack traces | Exceptions, failed operations, recoverable errors |
| **CRITICAL** | Critical failures | System shutdown, unrecoverable errors |

### Development Configuration
```env
FLASK_ENV=development
LOG_LEVEL=DEBUG
```

**Behavior:**
- Console: INFO and above (readable format)
- File: DEBUG and above (detailed with line numbers)

### Production Configuration
```env
FLASK_ENV=production
LOG_LEVEL=WARNING
```

**Behavior:**
- Console: WARNING and above (minimal output)
- File: WARNING and above (critical issues only)
- Rotating files prevent disk space issues

## Log Directory Structure

```
backend/logs/
├── app.log                 # Main application logs
├── app.log.1               # Backup 1 (10MB each)
├── app.log.2
├── app.log.3
├── app.log.4
└── app.log.5
```

**Features:**
- ✅ Automatic directory creation
- ✅ File rotation at 10MB
- ✅ Keeps 5 backup files (50MB total)
- ✅ Preserves older logs
- ✅ Timestamps for all entries

## Log Format

### Console Output (Development)
```
2026-04-21 15:30:45 - ai_dj_server - INFO - Server started on 0.0.0.0:5000
2026-04-21 15:30:46 - config - DEBUG - Configuration loaded successfully
```

### File Output (Detailed)
```
2026-04-21 15:30:45 - ai_dj_server - INFO - [ai_dj_server.py:45] - Server started on 0.0.0.0:5000
2026-04-21 15:30:46 - config - DEBUG - [config.py:120] - Configuration loaded successfully
2026-04-21 15:30:47 - ai_dj_server - ERROR - [api.py:92] - Failed to process audio file
Traceback (most recent call last):
  File "api.py", line 90, in process_audio
    return librosa.load(file_path)
FileNotFoundError: [Errno 2] No such file or directory: '/tmp/audio.wav'
```

## Usage Examples

### Basic Logging
```python
from config import get_config

config = get_config()
log = config.get_logger(__name__)

# Info level (standard operations)
log.info(f"Processing audio file: {filename}")
log.info(f"Generated {num_transitions} transitions")

# Warning level (potential issues)
log.warning(f"ML model not found, using defaults")
log.warning(f"Memory usage at {usage_percent}%")

# Error level (exceptions and failures)
try:
    result = dangerous_operation()
except Exception as e:
    log.error(f"Failed to process: {e}", exc_info=True)

# Debug level (development only)
log.debug(f"Audio shape: {audio_data.shape}")
log.debug(f"Sample rate: {sample_rate}")
```

### Exception Logging
```python
import traceback

try:
    process_audio_file(filepath)
except FileNotFoundError as e:
    log.error(f"Audio file not found: {filepath}", exc_info=True)
    # exc_info=True includes full traceback in logs
except Exception as e:
    log.error(f"Unexpected error processing {filepath}: {e}", exc_info=True)
    raise
```

### Performance Monitoring
```python
import time

start = time.time()
log.info("Starting long operation...")

try:
    result = long_running_function()
    duration = time.time() - start
    log.info(f"Long operation completed in {duration:.2f}s")
except Exception as e:
    log.error(f"Long operation failed: {e}", exc_info=True)
```

## File Rotation Details

### When Rotation Happens
- **Size-based:** File rotates when it reaches 10MB
- **Automatic:** Happens on first write after size exceeded
- **No data loss:** Current content moved to backup file

### Backup Files
- Maximum 5 backup files kept
- Named: `app.log.1`, `app.log.2`, ... `app.log.5`
- Oldest backup deleted when new one needed
- Each backup = ~10MB

### Rotation Example
```
Time    File Size    Action
---     ---------    ------
Start   0MB          app.log created
...
10MB    10MB         Size limit reached
Next    ~1MB         app.log → app.log.1 (rotated)
        ~1MB         New app.log started
```

## Troubleshooting

### Logs Not Appearing

**Problem:** No logs in console or files

**Solutions:**
1. Check `backend/logs/` directory exists and is writable
2. Verify `LOG_LEVEL` environment variable is set correctly
3. Check file permissions: `ls -la backend/logs/`
4. Verify logger name is correct: `log = config.get_logger(__name__)`

```bash
# Check if directory exists and is writable
ls -la backend/logs/
# Fix permissions if needed
chmod 755 backend/logs/
```

### Log Files Growing Too Large

**Problem:** `app.log` file is very large

**Solution:** Log rotation is working correctly (5 backups of 10MB each = 50MB max)

**Actions:**
1. Reduce LOG_LEVEL in .env: `LOG_LEVEL=INFO` (instead of DEBUG)
2. Archive old logs: `tar czf app.log.backup.tar.gz app.log.*`
3. Delete backups after archiving

### Missing File Information

**Problem:** Cannot find which function produced a log line

**Solution:** Use file handler logs (in `backend/logs/`)

File logs include `[filename:lineno]`:
```
2026-04-21 15:30:47 - ai_dj_server - ERROR - [api.py:92] - Failed to process
                                              ^^^^^^^^^^^
                                              File and line number
```

### Performance Issues

**Problem:** Application slow due to logging

**Solution:** Adjust log levels and rotation

```env
# Production config - minimal logging
FLASK_ENV=production
LOG_LEVEL=WARNING

# Or use INFO for balanced logging
LOG_LEVEL=INFO
```

## Best Practices

✅ **DO**
- Use appropriate log levels (INFO for standard ops, DEBUG for details)
- Include `exc_info=True` for exception logging
- Use structured messages with context
- Log important state changes
- Include relevant variables in messages

❌ **DON'T**
- Use `print()` instead of logging
- Log sensitive data (passwords, tokens, PII)
- Log at DEBUG level in production
- Ignore exceptions silently
- Log same message repeatedly without context

## Integration Checklist

- [x] Logging configured in `config.py`
- [x] Rotating file handlers with 10MB limit
- [x] Separate console and file outputs
- [x] Configurable via .env file
- [x] Automatic directory creation
- [x] File rotation keeps 5 backups
- [x] Detailed formatting with line numbers
- [ ] Replace all print() in ai_dj_server.py
- [ ] Add exception handling with logging
- [ ] Test log rotation with long-running operations

## Configuration Reference

### Environment Variables

```env
# Log Level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
LOG_LEVEL=DEBUG

# Flask Environment affects console output
FLASK_ENV=development  # Console shows DEBUG level logs
FLASK_ENV=production   # Console only shows WARNING level logs
```

### Code Configuration

```python
# Access logger
from config import get_config
config = get_config()
log = config.get_logger(__name__)

# Check current settings
print(f"Log level: {config.log_level}")
print(f"Log directory: {config.logs_dir}")
print(f"Debug mode: {config.flask_debug}")
```

### Files Modified

- `backend/config.py` - Enhanced get_logger() with rotating handlers
- `backend/logging_config.py` - Standalone logging setup module
- `backend/.env` - LOG_LEVEL configuration
- `.gitignore` - Logs directory excluded from git

## Log File Locations

- **Development:** `backend/logs/app.log`
- **Testing:** `backend/logs/test_app.log`
- **Production:** `/var/log/ai_dj/app.log` (recommended to configure)

View logs in real-time:
```bash
# Follow main log file
tail -f backend/logs/app.log

# View last 100 lines
tail -100 backend/logs/app.log

# Search for errors
grep ERROR backend/logs/app.log

# Count log lines by level
grep INFO backend/logs/app.log | wc -l
grep ERROR backend/logs/app.log | wc -l
```

## Performance Impact

- **File rotation:** Minimal overhead (~1ms per write)
- **Console output:** Negligible in development
- **Memory:** Each logger instance ~2KB
- **Disk usage:** Capped at ~50MB (5 × 10MB backups)

## Next Steps

1. ✅ Logging system configured
2. Update `ai_dj_server.py` to use logging instead of print()
3. Add error handling with structured exceptions
4. Monitor logs during testing
5. Adjust log levels based on production needs
