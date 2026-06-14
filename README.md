# ExpenseIQ

**AI-Powered Personal Finance Management Desktop Application**

Version 1.0 | Author: Lokesh Sharma

ExpenseIQ is a production-ready desktop application for tracking income, expenses, budgets, savings goals, analytics, AI-powered insights, reports, and notifications.

## Features

| Module | Capabilities |
|--------|-------------|
| **Dashboard** | Live metrics, smart insights, chart overview |
| **Transactions** | CRUD, search, date/category filters |
| **Categories** | Income/expense category management |
| **Budgets** | Monthly limits with progress alerts |
| **Goals** | Savings targets with achievement tracking |
| **Analytics** | Interactive charts (bar, pie, line) |
| **Reports** | PDF, Excel, CSV export |
| **AI Assistant** | Context-aware chat with Google Gemini |
| **Notifications** | Budget, goal, and summary alerts |
| **Settings** | Theme, currency, AI keys, backup/restore |

## Tech Stack

- **Python 3.11** (recommended for PySide2)
- **PySide2** — Qt desktop UI
- **SQLite + SQLAlchemy 2.0** — ORM and persistence
- **Alembic** — Database migrations
- **Pandas, Matplotlib, ReportLab, OpenPyXL** — Analytics and exports
- **Google Generative AI SDK** — AI Assistant integration

## Quick Start

```bash
# 1. Clone and enter project
cd ExpenseIQ

# 2. Create virtual environment
python3.11 -m venv venv
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment (optional)
cp .env.example .env

# 5. Run the application
python main.py
```

## Project Structure

```
ExpenseIQ/
├── main.py                 # Application entry point
├── alembic/                # Database migration scripts
├── alembic.ini             # Alembic configuration
├── .env.example            # Environment variable template
├── requirements.txt        # Python dependencies
├── pytest.ini              # Test configuration
├── app/
│   ├── config/             # Centralized configuration
│   ├── core/               # Logging, error handling
│   ├── ai/                 # Google Gemini integration
│   ├── controllers/        # MVC controllers
│   ├── database/           # Connection, migrations, sessions
│   ├── models/             # SQLAlchemy ORM models
│   ├── repositories/       # Data access layer
│   ├── reports/            # PDF, Excel, CSV exporters
│   ├── services/           # Business logic
│   ├── ui/                 # Theme and chart styling
│   ├── utils/              # Helpers, formatters, paths
│   ├── views/              # Screen-level UI
│   └── widgets/            # Reusable UI components
├── data/                   # Database, settings, logs (auto-created)
├── docs/                   # Documentation
└── tests/                  # Unit tests (140+ tests)
```

## Architecture

```
Presentation  →  Views / Widgets (PySide2)
Controller    →  Controllers (MVC coordination)
Business      →  Services (validation, aggregation)
Data Access   →  Repositories (CRUD, queries)
Database      →  SQLite via SQLAlchemy + Alembic
```

## Testing

```bash
# Run all unit tests
pytest

# Run with verbose output
pytest -v

# Run a specific module
pytest tests/test_auth.py -v
```

## Documentation

| Document | Description |
|----------|-------------|
| [docs/SETUP.md](docs/SETUP.md) | Detailed installation and first-run guide |
| [docs/PRODUCTION.md](docs/PRODUCTION.md) | Logging, config, migrations, deployment |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | System design and module overview |
| [.env.example](.env.example) | Environment variable reference |

## Database Migrations

```bash
# Apply all pending migrations
alembic upgrade head

# Check current revision
alembic current

# Create a new migration after model changes
alembic revision --autogenerate -m "describe change"
```

Migrations run automatically on application startup.

## License

Private project — Lokesh Sharma
