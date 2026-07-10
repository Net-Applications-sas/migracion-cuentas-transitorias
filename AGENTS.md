# migracion-rpa-cuentas-transitorias

RPA bot that automates SAP GUI to migrate transitory accounts (CO/ES locale). Built with Python 3.11.

## Quick commands

```powershell
uv run pytest                    # all tests
uv run pytest tests/unit/        # unit tests only
uv run pytest tests/unit/test_validators.py -k "test_valid_customer_number"
ruff check .                     # lint (E/W/F/UP/B/I selects)
ruff format . --check            # format check (Black-like: 88 cols, double quotes)
uv run python -m app.main        # run the bot
```

## Architecture

- `app/domain/` — pure business logic & interfaces (entities, ports, validators). Zero I/O.
- `app/application/` — orchestration (user_stories/us*.py = AA user story tasks, functions/ = helpers).
- `app/adapters/` — I/O implementations (SQL Server via pyodbc, SAP GUI via COM/pywin32, email/Hotmail).
- `app/lib/` — cross-cutting (custom logging with auto-screenshots on error, retry decorator, exceptions).

Hexagonal (ports & adapters): `domain/ports/database.py` defines `PDataBase` ABC; `adapters/sqlserver.py` implements it.

## Key details

- **Package manager**: `uv` (not pip). Add deps with `uv add`, dev deps with `uv add --dev`.
- **Config**: `.env` loaded at runtime via pydantic-settings `Settings` class. Use double-underscore delimiter: `DATABASE__IP`, `LOGS__ROOT_FOLDER`, etc.
- **Database**: SQL Server via ODBC Driver 17. Schema `mig_cuentas_transitorias`, table `parametros` with columns `nombre`, `valor`, `tipo_dato` (one of STRING/INT/BOOLEAN/LIST).
- **Logging**: Custom `DailyFileHangler` rotates daily (`LOG_<COMPUTERNAME>_<USERNAME>_YYYYMMDD.log`). `logger.error(...)` automatically takes a screenshot (pyautogui) and appends path to the message.
- **SAP GUI**: COM-based via pywin32 (`SapGuiAdapter`). Requires SAP GUI Scripting enabled client+server-side. Falls back gracefully on non-Windows.
- **Test double**: `app/adapters/sap/fake_sap.py` lets workflow tests run without SAP Logon.

## Gotchas

- Several files (`app/application/example_workflow.py`, `app/adapters/sap/sap_gui.py`, `tests/unit/test_example_workflow.py`) import from `rpa_core.*` — those are stale migration templates and will fail if executed. The actual working codebase uses `app.*` imports locally. **Do not add `rpa_core` as a dependency; delete or rewrite those files instead.**
- The `DatabaseModel` in `app/domain/entities/database.py` uses both `@dataclass` + `BaseModel` — unusual combo, but intentional for frozen + pydantic validation.
- No conftest.py or pytest config files exist; tests are discovered by pytest convention.
