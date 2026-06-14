# ExpenseIQ Architecture

## System Overview

ExpenseIQ follows a layered MVC architecture with clear separation between UI, business logic, data access, and persistence.

```
┌─────────────────────────────────────────────────────────┐
│                    Presentation Layer                    │
│  Views (screens) + Widgets (reusable components)         │
│  PySide2 / Qt                                          │
├─────────────────────────────────────────────────────────┤
│                    Controller Layer                      │
│  ApplicationController, AnalyticsController, etc.      │
│  Signal/slot wiring, async coordination                │
├─────────────────────────────────────────────────────────┤
│                    Service Layer                         │
│  Business logic, validation, aggregation               │
│  AuthService, TransactionService, InsightsService...   │
├─────────────────────────────────────────────────────────┤
│                    Repository Layer                      │
│  CRUD operations, search, aggregate queries              │
│  TransactionRepository, UserRepository...              │
├─────────────────────────────────────────────────────────┤
│                    Database Layer                        │
│  SQLAlchemy ORM + Alembic migrations + SQLite            │
└─────────────────────────────────────────────────────────┘
```

## Core Infrastructure

| Component | Path | Purpose |
|-----------|------|---------|
| AppConfig | `app/config/app_config.py` | Environment-driven configuration |
| Logging | `app/core/logging_config.py` | Rotating file + console logging |
| Error Handler | `app/core/error_handler.py` | Global exception capture |
| Migrations | `app/database/migration_service.py` | Alembic schema management |
| Paths | `app/utils/paths.py` | Data, logs, backups directory resolution |

## Module Map

### Authentication
- `AuthService` → bcrypt password hashing, login/register
- `SessionManager` → Remember Me persistence
- `AuthWindow` → Login and registration screens

### Financial Data
- `TransactionService` + `TransactionRepository` → CRUD, search, aggregates
- `CategoryService` → Category management
- `DashboardService` → Monthly metrics
- `AnalyticsService` → Pandas aggregation for charts
- `InsightsService` → Smart insight generation

### Planning
- `BudgetService` → Monthly limits with 80%/100% alerts
- `GoalService` → Savings targets with achievement detection

### Reporting and AI
- `ReportService` + exporters → PDF, Excel, CSV
- `AIAssistantService` + `AIContextService` → Context-aware chat
- `AIChatClient` → Google Gemini integration

### Notifications
- `NotificationService` → Budget, goal, summary alerts
- `NotificationController` → Toast popups and history

### Settings
- `SettingsService` → Theme, currency, AI keys, backup/restore
- `SettingsController` → UI coordination

## Data Flow Example

**Adding a transaction:**

```
TransactionView (user clicks Save)
  → TransactionDialog validates input
    → TransactionService.create()
      → CategoryRepository (verify category)
      → TransactionRepository.create()
        → session_scope() → commit
  → data_changed signal emitted
    → DashboardView.refresh()
    → BudgetView.refresh()
    → InsightsService.generate()
    → NotificationService.run_checks()
```

## Database Schema

```
users ──┬── transactions ──── categories
        ├── notifications
        └── chat_conversations ── chat_messages

budgets ──── categories
goals (standalone)
```

## Configuration Sources

| Source | File | Contents |
|--------|------|----------|
| Environment | `.env` | App env, logging, database URL, AI keys |
| User Settings | `data/settings.json` | Theme, currency, AI keys (UI-managed) |
| Session | `data/session.json` | Remember Me token |

Priority: User settings (AI keys) > Environment variables > Defaults

## Testing Strategy

- **Unit tests** in `tests/` — 140+ tests covering all service layers
- In-memory SQLite for repository/service tests
- `monkeypatch` for `session_scope` isolation
- `pytest.ini` for test discovery configuration

Run: `pytest` or `pytest -v`

## Extension Points

| To Add | Where |
|--------|-------|
| New screen | `app/views/` + register in `main_window.py` |
| New data entity | `app/models/` → repository → service → view |
| New export format | `app/reports/` + `ReportsController` |
| Schema change | Modify model → `alembic revision --autogenerate` |
| New insight type | `InsightsService._build_*` method |
