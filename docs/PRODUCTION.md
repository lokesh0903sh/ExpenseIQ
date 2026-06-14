# ExpenseIQ Production Guide

Configuration, logging, error handling, migrations, and deployment best practices.

## Environment Configuration

All production settings are managed through environment variables loaded from `.env` via `python-dotenv`.

### Core Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `APP_ENV` | `development` | `development`, `production`, or `testing` |
| `APP_DEBUG` | `false` | Enable debug mode |
| `LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` |
| `LOG_TO_FILE` | `true` | Write logs to rotating file |
| `LOG_FILE_MAX_BYTES` | `5242880` | Max log file size (5 MB) |
| `LOG_FILE_BACKUP_COUNT` | `5` | Number of rotated log files to keep |
| `DATABASE_URL` | `sqlite:///data/expenseiq.db` | SQLAlchemy connection string |
| `DB_ECHO` | `false` | Log SQL queries to console |

### Production `.env` Example

```env
APP_ENV=production
APP_DEBUG=false
LOG_LEVEL=WARNING
LOG_TO_FILE=true
DB_ECHO=false
```

## Logging System

Logging is configured in `app/core/logging_config.py` and initialized at startup in `main.py`.

### Handlers

| Handler | Output | When |
|---------|--------|------|
| Console | stdout | Always |
| RotatingFileHandler | `data/logs/expenseiq.log` | When `LOG_TO_FILE=true` |

### Log Format

```
2026-06-14 10:30:00 [INFO] app.services.auth_service (auth_service.py:42) — User logged in
```

### Usage in Code

```python
import logging
logger = logging.getLogger(__name__)

logger.info("Operation completed")
logger.warning("Budget threshold reached")
logger.error("Failed to export report", exc_info=True)
```

### Production Recommendations

- Set `LOG_LEVEL=WARNING` in production to reduce noise
- Monitor `data/logs/expenseiq.log` for errors
- Log files rotate automatically at 5 MB (configurable)

## Exception Handling

### Service-Layer Exceptions

All business logic errors inherit from `ServiceError` in `app/services/exceptions.py`:

| Exception | Use Case |
|-----------|----------|
| `ValidationError` | Invalid user input |
| `AuthenticationError` | Login failure |
| `DatabaseError` | Database operation failure |
| `ConfigurationError` | Invalid app configuration |
| `MigrationError` | Alembic migration failure |
| `AIConfigurationError` | Missing AI credentials |
| `AIRequestError` | AI provider request failure |

### Global Error Handler

`app/core/error_handler.py` installs:

1. **`sys.excepthook`** — catches uncaught Python exceptions, logs full traceback, shows error dialog
2. **Qt message handler** — logs Qt critical/fatal messages

### Handling Errors in Views

```python
from app.core.error_handler import handle_service_error
from app.services.exceptions import ValidationError

try:
    self._service.create(...)
except ValidationError as exc:
    self._banner.show_error(exc.message)
except Exception as exc:
    self._banner.show_error(handle_service_error(exc))
```

## Configuration Management

Centralized in `app/config/app_config.py`:

```python
from app.config.app_config import get_app_config

config = get_app_config()
print(config.environment)   # development | production | testing
print(config.log_level)     # INFO
print(config.database_url)  # sqlite:///...
```

Settings are loaded once at startup as a singleton. User preferences (theme, currency, AI keys) are stored separately in `data/settings.json` via `SettingsService`.

## Database Migrations

ExpenseIQ uses **Alembic** for schema versioning.

### Automatic Migrations

Migrations run on every application startup via `AppService.initialize_database()`:

1. If database is empty → `alembic upgrade head` (creates all tables)
2. If legacy database exists (from `create_all`) → `alembic stamp head` (records revision)
3. If migration fails → falls back to `create_all`

### Manual Migration Commands

```bash
# Apply all pending migrations
alembic upgrade head

# Show current revision
alembic current

# Show migration history
alembic history

# Rollback one revision
alembic downgrade -1

# Generate migration after model changes
alembic revision --autogenerate -m "add new column"
```

### Creating New Migrations

1. Modify ORM models in `app/models/`
2. Generate migration:
   ```bash
   alembic revision --autogenerate -m "describe your change"
   ```
3. Review the generated file in `alembic/versions/`
4. Apply: `alembic upgrade head`

### Current Schema (Revision 001)

Tables: `users`, `categories`, `transactions`, `budgets`, `goals`, `notifications`, `chat_conversations`, `chat_messages`

## Backup and Restore

### Via Settings UI

**Settings → Data Management → Backup Database** saves a `.db` copy.

**Settings → Data Management → Restore Database** replaces the current database (with confirmation).

### Manual Backup

```bash
cp data/expenseiq.db data/backups/expenseiq_backup_$(date +%Y%m%d).db
```

### Before Upgrading

1. Back up the database
2. Apply migrations: `alembic upgrade head`
3. Verify the application starts correctly
4. Run tests: `pytest`

## Deployment Checklist

- [ ] Python 3.11 virtual environment created
- [ ] `pip install -r requirements.txt` completed
- [ ] `.env` configured with `APP_ENV=production`
- [ ] `LOG_LEVEL` set appropriately
- [ ] Database migrations applied (`alembic upgrade head`)
- [ ] Test suite passes (`pytest`)
- [ ] AI API keys configured (if using AI Assistant)
- [ ] Backup strategy in place for `data/expenseiq.db`
- [ ] Log rotation verified (`data/logs/`)

## Security Notes

- API keys stored in `data/settings.json` are local to the machine
- Passwords are hashed with bcrypt before storage
- `.env` and `data/` are gitignored — never commit secrets
- Database is local SQLite — no network exposure by default
