# Recruitment ATS — Project Reference

## What this is
An internal Applicant Tracking System for a company to manage the full recruitment lifecycle:
Screening → Exam → HR Screen → Technical Interview → Offer → Onboarding/Rejected.

No candidate login. Candidates receive email updates and time-limited exam links only.
Four internal roles: **Admin, HR/Recruiter, Hiring Manager, Interviewer**.

---

## Tech Stack

| Layer | Tool |
|---|---|
| Frontend | React 18 + Vite + TypeScript + Tailwind CSS v4 + shadcn/ui |
| State | TanStack Query (server) + Zustand (auth) |
| Forms | React Hook Form + Zod v4 |
| Drag-and-drop | @hello-pangea/dnd |
| Charts | Recharts |
| Backend | FastAPI (Python) + SQLAlchemy 2.0 async + Pydantic v2 |
| Auth | JWT (15 min access + 7 day refresh) stored in `user_sessions` table |
| DB | PostgreSQL 16 — 62 tables, fully normalized to BCNF |
| Queue | Celery + Redis |
| Scheduler | Celery Beat (single replica — never scale this) |
| Migrations | Alembic |
| Dev | Docker Compose (7 services) |

---

## Project Structure

```
recruitment-ats/
├── docker-compose.yml          # db, redis, api, worker, beat, flower, frontend
├── backend/
│   ├── requirements.txt
│   ├── alembic.ini
│   └── app/
│       ├── main.py             # FastAPI app, CORS, router registration
│       ├── core/
│       │   ├── config.py       # pydantic-settings from .env
│       │   ├── database.py     # async engine + SyncSessionLocal for Celery
│       │   ├── auth.py         # JWT, bcrypt helpers
│       │   └── dependencies.py # get_current_user, require_roles()
│       ├── models/             # 62 SQLAlchemy models (all tables)
│       ├── schemas/            # Pydantic request/response schemas
│       ├── routers/            # FastAPI routers (all at /api/v1/*)
│       ├── services/           # storage, email, resume_parser, activity
│       ├── tasks/              # Celery tasks (email, exam, sla, document)
│       └── migrations/         # Alembic env.py + seed.py
└── frontend/
    └── src/
        ├── App.tsx             # Routes
        ├── api/                # Typed Axios clients (jobs, candidates, applications, exams, interviews)
        ├── store/auth.ts       # Zustand auth store with persist
        ├── components/
        │   ├── shared/         # DashboardLayout, Sidebar (role-based nav)
        │   └── pipeline/       # KanbanBoard (drag-and-drop)
        └── pages/
            ├── auth/           # LoginPage
            ├── dashboard/      # DashboardPage (live KPIs)
            ├── jobs/           # JobsPage, JobDetailPage (Kanban + List)
            ├── candidates/     # CandidatesPage (search, upload, CSV import)
            ├── exams/          # ExamsPage (question bank builder)
            ├── exam-portal/    # ExamPortalPage (public, /exam/:token)
            ├── analytics/      # AnalyticsPage (Recharts)
            └── admin/          # AdminPage (user management)
```

---

## API Routes (all prefixed /api/v1)

| Prefix | Router file | Key endpoints |
|---|---|---|
| /auth | routers/auth.py | POST /login, /refresh, /logout, GET /me |
| /users | routers/users.py | CRUD (admin-only), /lookup/roles |
| /jobs | routers/jobs.py | CRUD, /lookup/departments, /lookup/types |
| /candidates | routers/candidates.py | CRUD, /{id}/documents, /{id}/comments, /import/csv |
| /applications | routers/applications.py | create, /kanban/{job_id}, /{id}/advance, /{id}/reject, /{id}/history |
| /exams | routers/exams.py | /banks CRUD, /send, /attempts, /portal/{token} GET+POST |
| /interviews | routers/interviews.py | schedules CRUD, /templates CRUD |
| /scorecards | routers/scorecards.py | POST /?application_id=, GET /{application_id} |
| /offers | routers/offers.py | create, GET/PATCH /{application_id}, /revisions |
| /notifications | routers/notifications.py | list, /{id}/read, /read-all |
| /analytics | routers/analytics.py | GET /summary |

---

## Database Design Principles
- All status/type values in lookup tables (no magic strings in entity tables)
- UUIDs as primary keys on all entity tables
- Soft deletes on `users` and `jobs` (`deleted_at TIMESTAMPTZ`)
- 3-layer audit: column timestamps → domain history tables → `audit_logs` (DB triggers)
- `candidates` stores identity only; `applications` stores the pipeline journey
- `candidate_documents` replaces `resume_url` (versioned, storage_key not public URL)
- `exam_attempts.token` is a UUID used as the public exam link key (no auth required)

---

## Celery Task Queues

| Queue | Tasks | Beat schedule |
|---|---|---|
| email | send_status_email, poll_imap_inbox | poll every 5 min |
| exams | expire_stale_attempts | every 15 min |
| sla | detect_breaches | hourly |
| documents | process_csv_import, parse_resume | on-demand only |

---

## What's Done vs Pending

### Done ✅
- Phase 1: Scaffold, all 62 DB models, JWT auth, login flow
- Phase 2: Jobs CRUD, Candidates CRUD, Kanban pipeline, CSV import, document upload
- Phase 3: Question banks, exam links, public exam portal, MCQ auto-grading
- Phase 4: Interview scheduling, scorecard templates, vote tally
- Phase 5: Email service (SMTP outbound + IMAP inbound), Celery tasks
- Phase 6: Offer creation + revision rounds, SLA breach detection
- Phase 7: Analytics dashboard (Recharts), Admin user management

### Pending ❌
- **Alembic migration not yet generated** — models exist but `alembic revision --autogenerate` has not been run
- **`.env` file not created** — needed to start Docker Compose
- **Onboarding router** — `routers/onboarding.py` is a stub; `OnboardingTemplate`, `OnboardingTemplateItem`, `OnboardingProgress` models exist but no endpoints
- **Email templates UI** — no admin page to create/edit `EmailTemplate` rows (currently must be inserted manually in DB)
- **SMTP config UI** — `SmtpConfiguration` model exists but no admin page to set SMTP credentials via UI

---

## How to Start (first time)

```bash
# 1. Create .env in backend/
cp backend/.env.example backend/.env   # or create manually

# Required .env keys:
# DATABASE_URL=postgresql+asyncpg://ats:ats@db:5432/ats
# DATABASE_SYNC_URL=postgresql+psycopg2://ats:ats@db:5432/ats
# SECRET_KEY=<random-32-chars>
# REDIS_URL=redis://redis:6379/0
# UPLOAD_DIR=/app/uploads
# ENVIRONMENT=development

# 2. Start all services
docker compose up -d

# 3. Run migrations + seed
docker compose exec api alembic revision --autogenerate -m "initial"
docker compose exec api alembic upgrade head
docker compose exec api python -m app.migrations.seed

# 4. Create first admin user (via API or psql)
# POST /api/v1/auth/register is not implemented yet
# Insert directly:
docker compose exec db psql -U ats -d ats -c "
  INSERT INTO users (user_id, first_name, last_name, email, password_hash, role_id, is_active)
  VALUES (gen_random_uuid(), 'Admin', 'User', 'admin@company.com',
    '\$2b\$12\$<bcrypt-hash-of-password>', 1, true);
"

# 5. Open frontend
# http://localhost:5173
```

---

## Key Design Decisions to Know
1. `Candidate ≠ Application` — one candidate, many job applications
2. Exam portal at `/exam/:token` is fully public (no auth) — token is the gate
3. Celery Beat must run as exactly 1 replica (never scale it)
4. All statuses are FK references to lookup tables — never hardcoded strings
5. `SyncSessionLocal` (psycopg2) is used inside Celery workers; async engine is API-only
6. Tailwind v4 uses CSS-first config (`@import "tailwindcss"` in index.css) — no tailwind.config.js
7. Zod v4 is installed — use `z.string().min(1)` not `required_error` param syntax
