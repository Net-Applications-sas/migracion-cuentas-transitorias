# migracion-rpa-cuentas-transitorias

RPA bot that automates SAP GUI to migrate transitory accounts (CO/ES locale). Built with Python 3.11.

## Quick commands

```powershell
uv run pytest                       # all tests
uv run pytest tests/unit/           # unit tests only
uv run pytest tests/unit/test_validators.py -k "test_valid_customer_number"
uv run pytest tests/unit/test_config_params.py -k "test_run_validation_example_returns_expected_values"
ruff check .                        # lint (E/W/F/UP/B/I selects)
ruff check . --fix                  # auto-fix lint issues
ruff format . --check               # format check (Black-like: 88 cols, double quotes)
ruff format .                       # auto-format all files
uv run python -m app.main           # run the bot
uv add <package>                    # add production dependency
uv add --dev <package>              # add dev dependency
```

Makefile commands (requires GitBash on Windows):

```bash
make help           # show available commands
make test           # run all tests (uv run pytest tests -vv)
make check          # run ruff linter
make fix            # auto-fix ruff issues
make clean          # remove __pycache__, .pytest_cache, .ruff_cache
make git-graph      # show git log with graph
```

## Architecture

### Hexagonal (Ports & Adapters)

```
┌─────────────────────────────────────────────────────┐
│  app/main.py  (entry point)                         │
├─────────────────────────────────────────────────────┤
│  app/application/  (orchestration)                  │
│  ├── bootstrap.py        → DI container             │
│  ├── contex.py           → AppContext dataclass     │
│  ├── pipeline.py         → user story orchestrator  │
│  ├── functions/          → helpers                  │
│  │   └── config_params.py→ DB config loader + types │
│  ├── notifications/      → email notification svc   │
│  │   ├── messages.py     → Jinja2 template renderer │
│  │   ├── template.html   → HTML email template      │
│  │   └── notification_service.py                    │
│  └── user_stories/       → concrete user stories    │
│      └── us00_despliegue_ambiente.py                │
├─────────────────────────────────────────────────────┤
│  app/domain/  (pure business logic, zero I/O)       │
│  ├── config.py            → Settings (pydantic)     │
│  ├── validators.py        → pure functions          │
│  ├── entities/            → domain models           │
│  │   ├── database.py      → DatabaseModel           │
│  │   ├── notificacion.py  → Email value object      │
│  │   └── services/        → (reserved)              │
│  └── ports/               → ABC interfaces          │
│      ├── database.py      → PDataBase               │
│      ├── notificacion.py  → EmailSender             │
│      └── user_stories/                             │
│          └── us_basics.py → UserStory               │
├─────────────────────────────────────────────────────┤
│  app/adapters/  (I/O implementations)               │
│  ├── database/                                      │
│  │   └── sqlserver.py     → PDataBase impl (pyodbc) │
│  ├── email/                                         │
│  │   └── ews_service.py   → EmailSender (exchangelib)│
│  └── sap/                                           │
│      └── sap_logon.py     → (empty — pending impl)  │
├─────────────────────────────────────────────────────┤
│  app/lib/  (cross-cutting)                          │
│  ├── exceptions.py        → RpaError hierarchy      │
│  ├── logging_config.py    → DailyFileHangler +      │
│  │                           LoggingError Logger    │
│  └── retry.py             → @retry decorator        │
└─────────────────────────────────────────────────────┘
```

### Layer responsibilities

- **`app/domain/`** — Pure business logic & interfaces (entities, ports, validators). Zero I/O. No imports from outside the domain layer. Functions are pure and testable without mocking.
- **`app/application/`** — Orchestration layer. `bootstrap.py` builds the dependency graph (DI container). `pipeline.py` executes a list of `UserStory` implementations sequentially, notifying on start/error/complete. `ConexionDatabase` loads config from DB and converts typed values.
- **`app/adapters/`** — I/O implementations. `SQLServer` implements `PDataBase` via pyodbc. `EWSEmailSender` implements `EmailSender` via exchangelib (OAuth2/EWS). SAP adapter is pending (`sap_logon.py` is empty).
- **`app/lib/`** — Cross-cutting concerns. Custom logging with auto-screenshot on error. `@retry` decorator for flaky operations. Typed exception hierarchy.

## Key details

- **Package manager**: `uv` (not pip). Add deps with `uv add`, dev deps with `uv add --dev`. Lockfile: `uv.lock`.
- **Linter/Formatter**: `ruff` configured in `ruff.toml` — line-length 88, target py311, lint selects E/W/F/UP/B/I, double quotes, space indentation.
- **Python version**: `>=3.11` (enforced via `.python-version` and `pyproject.toml`).

### Configuration

`.env` loaded at runtime via `pydantic-settings` `Settings` class. Double-underscore delimiter maps env vars to nested models:

| Env var | Mapping | Type |
|---|---|---|
| `DATABASE__IP` | `settings.database.ip` | `DatabaseModel` (`@dataclass`+`BaseModel`) |
| `DATABASE__USERNAME` | `settings.database.username` | |
| `DATABASE__PASSWORD` | `settings.database.password` | |
| `DATABASE__DATABASE` | `settings.database.database` | |
| `DATABASE__SCHEMAA` | `settings.database.schemaa` | (typo preserved) |
| `LOGS__ROOT_FOLDER` | `settings.logs.root_folder` | `LoggingDataClass` (`@dataclass`) |
| `LOGS__MSG_INICIO` | `settings.logs.msg_inicio` | |
| `LOGS__MSG_FINAL` | `settings.logs.msg_final` | |
| `EWS__CLIENT_ID` | `settings.ews.client_id` | `EmailSenderSettings` (`@dataclass`) |
| `EWS__TENANT_ID` | `settings.ews.tenant_id` | |
| `EWS__USERNAME` | `settings.ews.username` | |
| `EWS__SECRET` | `settings.ews.secret` | |
| `EWS__SERVER` | `settings.ews.server` | |

### Database

SQL Server via ODBC Driver 17. Schema `mig_cuentas_transitorias` with tables:

- **`parametros`** — `nombre` (PK, NVARCHAR), `valor` (NVARCHAR), `tipo_dato` (CHECK: STRING/INT/BOOLEAN/LIST), `descripcion` (NVARCHAR nullable).
- **`correos`** — `correo` (PK, NVARCHAR), `negocio` (NVARCHAR), `nombre` (NVARCHAR), UNIQUE(correo, nombre).

DDL script: `.database/ddl-structure-migracion-cuentas-transitorias-tor.sql`.

### Logging

Custom `DailyFileHangler` (typo: should be `Handler`) rotates daily. Log filename format: `LOG_<COMPUTERNAME>_<USERNAME>_YYYYMMDD.log`. Log format: `%Y-%m-%d %H:%M:%S | LEVEL | logger: | message`.

`LoggingError` (custom `Logger` subclass) overrides `.error()` to:
1. Take a full-screen screenshot via `pyautogui.screenshot()`
2. Save to `logs/screenshots/ERROR_<COMPUTERNAME>_<USERNAME>_YYYYMMDD_HHMMSS.png`
3. Append screenshot path to the error message before delegating to `super().error()`

Configured in `bootstrap.py` via `setup_logging()`.

### Notifications (email)

- **Port**: `EmailSender` ABC in `domain/ports/notificacion.py`
- **Adapter**: `EWSEmailSender` in `adapters/email/ews_service.py` — uses `exchangelib` with OAuth2 credentials
- **Value object**: `Email` dataclass in `domain/entities/notificacion.py` (subject, body, to, cc, attachments)
- **Service**: `NotificationService` in `application/notifications/notification_service.py` — wraps sender + Jinja2 HTML template
- **Template**: `application/notifications/template.html` — responsive HTML email with Jinja2 variables (titulo, descripcion, proceso, estado, bot, fecha_hora)

### Pipeline / User Stories

- **Port**: `UserStory` ABC in `domain/ports/user_stories/us_basics.py` — requires `ejecutar()` method + `nombre` property (defaults to class name).
- **Orchestrator**: `Pipeline` in `application/pipeline.py` — iterates user stories, sends notifications on start, error, and completion. On failure, breaks and returns exit code 1.
- **Implemented stories**:
  - `DespligueAmbiente` (US00) — creates folders from DB config (e.g., `FolderLocal` + `RutaTemporales`).
- **Entry point**: `main.py` builds `AppContext` via `bootstrap()`, instantiates `Pipeline` with user stories, calls `pipeline.run()`.

### Configuration type system

`ConexionDatabase.get_database_config()` reads `parametros` table and converts values by type:

| tipo_dato | Python type | Conversion |
|---|---|---|
| `STRING` | `str` | direct cast |
| `INT` | `int` | `int(valor)`, fallback to `str` |
| `BOOLEAN` | `bool` | `true/1/si/sí/yes` → `True`, `false/0/no` → `False` |
| `LIST` | `list[str]` | split by `\|` pipe separator |

Unknown `tipo_dato` values fall back to STRING with a warning.

### Retry decorator

`app/lib/retry.py` provides `@retry(times=3, delay_seconds=2.0, exceptions=(Exception,))` for flaky GUI interactions. Wraps the decorated function with configurable retry count, delay, and catchable exceptions. Logs each failed attempt at WARNING level.

### Exception hierarchy

```
Exception
├── EWSEmailSenderError          (direct Exception child — legacy)
└── RpaError                     (base for all framework errors)
    ├── SapConnectionError        (SAP session lost)
    ├── SapElementNotFoundError   (GUI element not found after timeout)
    ├── EmailSenderError          (email send failure)
    ├── WorkflowError             (business-rule failure in workflow)
    └── NotImplementError         (contract not implemented)
```

### Dependencies

**Production** (from `pyproject.toml`):
- `exchangelib>=5.6.0` — EWS email via OAuth2
- `jinja2>=3.1.6` — HTML email templates
- `pyautogui>=0.9.54` — screenshot capture for error logging
- `pydantic>=2.13.4` — data validation
- `pydantic-settings>=2.14.2` — .env config loading
- `pyodbc>=5.3.0` — SQL Server connection

**Dev**:
- `ruff>=0.15.20` — linter + formatter

No test framework dependency — uses pytest from the Python standard library discovery.

## Known issues & pending work

### Stale migration templates

- `tests/unit/test_example_workflow.py` imports from `rpa_core.*` — this module does not exist. The test will fail if executed. **Do not add `rpa_core` as a dependency; rewrite or delete the file.**

### SAP adapter

- `app/adapters/sap/sap_logon.py` is **empty** — no implementation exists yet.
- `app/adapters/sap/fake_sap.py` is documented in AGENTS.md but **does not exist** — no SAP test double is available.

### Architecture notes

- `PDataBase` port (`domain/ports/database.py`) **imports `pyodbc`** and exposes `pyodbc.Cursor` / `pyodbc.Row` in its interface. This couples the domain to a specific database driver and is a known hexagonal purity violation.
- SQL queries in `config_params.py` use **f-string interpolation** instead of parameterized queries — potential SQL injection risk.
- `DatabaseModel` (`domain/entities/database.py`) combines `@dataclass(frozen=True, slots=True)` with `pydantic.BaseModel` — unusual but intentional for frozen + pydantic validation.

### Testing gaps

- No `conftest.py` or pytest configuration files exist; tests are discovered by pytest convention.
- Only **3 functional tests** exist (all in `tests/unit/`):
  - `test_validators.py` — 3 test cases for `is_valid_customer_number`
  - `test_config_params.py` — 1 test case for `ValidadorParametro.validar()`
- No tests for: `Pipeline`, `bootstrap`, `NotificationService`, `SQLServer`, `EWSEmailSender`, `DespligueAmbiente`, `ConexionDatabase`.

### Naming inconsistencies

Known typos in the codebase (intentional or not):
- `contex.py` → should be `context.py`
- `DailyFileHangler` → should be `DailyFileHandler`
- `LoggingError` → is a Logger subclass, not an Error
- `DespligueAmbiente` → should be `DespliegueAmbiente`
- `SCHEMAA` (in `.env` key) → should be `SCHEMA`
- `NotImplementError` → should be `NotImplementedError`
- Spanish/English mixed naming convention (e.g., `TipoDato` vs `Pipeline`).

### Email notification config

`.env` contains EWS credentials (`EWS__CLIENT_ID`, `EWS__TENANT_ID`, `EWS__USERNAME`, `EWS__SECRET`, `EWS__SERVER`). The file is listed in `.gitignore` to prevent accidental commits.

### Security notes

- `.env` is in `.gitignore` — credentials are not committed (but file exists in working copy).
- SQL queries use string interpolation — no parameterized queries.
- `TrustServerCertificate=yes` in SQL connection string disables TLS certificate validation.
- No input sanitization beyond the internal type converter.
