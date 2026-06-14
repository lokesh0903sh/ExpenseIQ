# ExpenseIQ Setup Guide

This guide walks you through installing and running ExpenseIQ from scratch.

## Prerequisites

| Requirement | Version | Notes |
|-------------|---------|-------|
| Python | 3.11 (recommended) | PySide2 has no wheels for 3.12+ |
| pip | Latest | Bundled with Python |
| OS | Linux, macOS, Windows | Tested on Linux |

## Step 1: Clone the Repository

```bash
git clone <repository-url> ExpenseIQ
cd ExpenseIQ
```

## Step 2: Create a Virtual Environment

```bash
python3.11 -m venv venv
source venv/bin/activate        # Linux / macOS
# venv\Scripts\activate         # Windows
```

Verify the correct Python version:

```bash
python --version
# Python 3.11.x
```

## Step 3: Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

This installs PySide2, SQLAlchemy, Alembic, Pandas, Matplotlib, ReportLab, OpenPyXL, Google Generative AI SDK, bcrypt, and pytest.

## Step 4: Configure Environment Variables

```bash
cp .env.example .env
```

Edit `.env` to customize settings. At minimum, no changes are required — defaults work out of the box.

Optional configuration:

```env
APP_ENV=development
LOG_LEVEL=INFO
OPENAI_API_KEY=sk-your-key-here
```

## Step 5: Run the Application

```bash
python main.py
```

On first launch, ExpenseIQ will:

1. Create the `data/` directory
2. Run database migrations (Alembic)
3. Seed default income/expense categories
4. Display the login screen

### First Account

1. Click **Register** on the login screen
2. Create a username, email, and password
3. Sign in to access the dashboard

## Step 6: Verify Installation

```bash
# Run the test suite
pytest

# Expected: all tests pass
```

## Data Directory

After first run, the following files are created automatically:

```
data/
├── expenseiq.db          # SQLite database
├── settings.json         # UI preferences (theme, currency, AI keys)
├── session.json          # Remember Me session (if enabled)
├── logs/
│   └── expenseiq.log     # Application log file
└── backups/              # Database backups (created on demand)
```

## AI Assistant Setup

The AI Assistant works in two modes:

1. **Local Insights** (default) — answers from your transaction data without an API key
2. **Gemini** — full AI-powered responses

To enable Gemini:

```env
# In .env
GEMINI_API_KEY=your-gemini-api-key
GEMINI_MODEL=gemini-2.0-flash
```

Or configure via **Settings → AI Configuration** in the app and enter your Gemini API key.

## Troubleshooting

### PySide2 installation fails

Use Python 3.11. PySide2 does not support Python 3.12+.

```bash
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Database errors on startup

Delete the database and restart (this removes all data):

```bash
rm data/expenseiq.db
python main.py
```

Or restore from a backup via **Settings → Data Management → Restore Database**.

### Log file location

Check `data/logs/expenseiq.log` for detailed error information.

## Next Steps

- Read [PRODUCTION.md](PRODUCTION.md) for deployment configuration
- Read [ARCHITECTURE.md](ARCHITECTURE.md) for system design details
