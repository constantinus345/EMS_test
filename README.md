# EMS_test — Mini Energy Management System Backend

A lightweight, self-contained Django + DRF + Celery backend representing core domains of an Energy Management System (EMS):

- **Multi-tenant organizations & RBAC** (`tenants`)
- **Renewable & battery storage assets (Solar / BESS)** (`plants`)
- **Power plant dispatch orders, external gateway/market integrations & settlement** (`operations`)

> **Time expectation (~30 minutes before the interview):**  
> Please **don't** spend hours on this! This repository is intentionally small so you can get oriented quickly:
> 1. **~5 min**: Clone/install and run `pytest` (runs locally in seconds on SQLite—no Docker required).
> 2. **~10 min**: Skim the baseline code on `master` to see the domain model and existing conventions.
> 3. **~15 min**: Review **Pull Request #1** on GitHub as if you were the Backend Tech Lead reviewing an AI-assisted PR before production release.
>
> Jot down your prioritized review findings (blockers vs. follow-ups). **No need to push code or open a PR beforehand**—during our 1-hour live session we will walk through your review, pair on fixing and testing 1–2 key issues (your usual AI coding tools are welcome), and discuss backend architecture and technical leadership.

---

## Quick Start (< 2 minutes)

Requires **Python 3.12+**.

### Using `uv` (recommended)

```bash
uv sync --extra dev
uv run pytest
```

### Using standard `venv` + `pip`

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

Optional lint check:

```bash
ruff check .
```

Optional PostgreSQL + Redis via Docker (not required to run tests):

```bash
docker compose up -d
DATABASE_URL=postgres://ems:ems@localhost:5432/ems REDIS_URL=redis://localhost:6379/0 python manage.py migrate
```

---

## Architecture Overview

```text
ems/            Django settings, URLs, Celery config (realtime_control & batch_settlement queues)
tenants/        Organization, Membership (ADMIN / TRADER / OPERATOR / VIEWER), RBAC permissions
plants/         Plant (SOLAR / BESS / HYBRID, power & grid limits, IANA timezone) & setpoint validation
operations/     DispatchOrder, AuditLog, pooled HTTP clients, DRF API endpoints
tests/          pytest-django test suite & shared multi-tenant fixtures
```

### Domain Conventions

- **Power & Sign Convention**:
  - `target_mw > 0`: **export / discharge** to the grid (revenue when market price > 0)
  - `target_mw < 0`: **import / charge** from the grid (cost when market price > 0)
  - `abs(target_mw)` must never exceed `plant.grid_limit_mw`.
- **Time & Intervals**:
  - All timestamps are stored in **UTC**.
  - Settlement days follow each `plant.timezone` (e.g., `Europe/Chisinau`, `Europe/Bucharest`)—meaning a local calendar day can be **23, 24, or 25 hours** around DST transitions.
  - Dispatch intervals are typically **15 minutes** (0.25h) or **1 hour** (1.0h).
- **Money**:
  - Use exact `Decimal` arithmetic (`EUR` / `EUR/MWh`).
