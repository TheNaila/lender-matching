# Loan Underwriting & Lender Matching Platform

This repository is a full-stack equipment-finance underwriting assignment built from the provided lender guideline PDFs. It demonstrates a policy-driven architecture where lender rules are stored as structured data and evaluated by reusable rule strategies instead of lender-specific matcher code.

## What is included

- FastAPI backend with SQLAlchemy persistence
- PostgreSQL-ready database schema (SQLite is supported for local/tests)
- Normalized lender, program/tier, policy criterion, underwriting run, match result, and criterion result models
- Extensible matching engine with composable rule checks
- Hatchet workflow adapter for parallel lender evaluation with local fallback
- React + TypeScript + Tailwind frontend
- Seed policies extracted from the uploaded Citizens Bank, Falcon, Advantage+, Apex, and EF Credit Box guideline PDFs
- Tests for critical matching and API behavior

## Quick start

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The backend defaults to `sqlite:///./dev.db` for local convenience. For PostgreSQL, set:

```bash
export DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/lender_matching
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Set `VITE_API_BASE_URL` if the API is not running at `http://localhost:8000`.

### Tests

```bash
cd backend
pytest
```

## Key documentation

- `docs/ARCHITECTURE.md` - domain model, database schema, API design, matching engine, rule model examples, workflow design, frontend structure, tests, and implementation plan
- `DECISIONS.md` - architectural decisions, assumptions, tradeoffs, and extensibility notes

## PDF policy translation

The sample lender PDFs were translated into editable policy seed records in `backend/app/seeds/lender_policies.py`. Each criterion includes a `source_reference` pointing back to the guideline source and human-readable rule rationale. Ambiguous requirements are documented in `DECISIONS.md`.
