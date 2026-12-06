# AEGIS — Enterprise AI Intelligence & Operations Platform

*Enterprise Intelligence. Autonomous Operations. Controlled AI.*

AEGIS is a multi-tenant enterprise platform unifying executive analytics,
financial/operational intelligence, a RAG-based corporate knowledge base, an
AI agent runtime (Claude-powered), workflow automation, risk & compliance
tracking, reporting, and AI governance.

See [docs/](docs/) for the full design:
- [PRODUCT_REQUIREMENTS.md](docs/PRODUCT_REQUIREMENTS.md)
- [SYSTEM_ARCHITECTURE.md](docs/SYSTEM_ARCHITECTURE.md)
- [DATABASE_DESIGN.md](docs/DATABASE_DESIGN.md)
- [API_SPECIFICATION.md](docs/API_SPECIFICATION.md)
- [SECURITY_DESIGN.md](docs/SECURITY_DESIGN.md)
- [IMPLEMENTATION_ROADMAP.md](docs/IMPLEMENTATION_ROADMAP.md)
- [DEVELOPMENT_STATUS.md](docs/DEVELOPMENT_STATUS.md) — what's real vs. stubbed, updated every phase

## Stack
FastAPI (async SQLAlchemy 2.0, Alembic) + PostgreSQL 16 + Next.js 14
(TypeScript, Tailwind) + Anthropic Claude. See
[SYSTEM_ARCHITECTURE.md](docs/SYSTEM_ARCHITECTURE.md).

## Local development (without Docker)

### 1. Database
Install PostgreSQL 16, then:
```sql
CREATE ROLE aegis WITH LOGIN PASSWORD 'aegis_dev_password';
CREATE DATABASE aegis OWNER aegis;
```

### 2. Backend
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env    # then edit JWT_SECRET and ANTHROPIC_API_KEY
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m app.seed.seed     # optional demo data
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```
API docs: http://localhost:8000/docs

### 3. Frontend
```powershell
cd frontend
npm install
copy .env.local.example .env.local
npm run dev
```
App: http://localhost:3000

### 4. Tests
```powershell
cd backend
# requires a second database: CREATE DATABASE aegis_test OWNER aegis;
.\.venv\Scripts\python.exe -m pytest tests/ -v
```

## Docker Compose
```powershell
docker compose up --build
```
Set `ANTHROPIC_API_KEY` (and optionally `VOYAGE_API_KEY` for real semantic
embeddings — see [DEVELOPMENT_STATUS.md](docs/DEVELOPMENT_STATUS.md)) in a
`.env` file at the repo root before starting.

## Demo login
After running the seed script:
- `admin@aegis-demo.com` / `DemoPass123!` (org admin)
- `exec@aegis-demo.com` / `DemoPass123!` (executive)
- `manager.sales@aegis-demo.com`, `manager.ops@aegis-demo.com` / `DemoPass123!` (managers)
- `employee@aegis-demo.com` / `DemoPass123!` (employee)

All seeded data is marked `is_demo`/`is_demo_data` and flagged as such in the UI.
