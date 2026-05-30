# Amanah Tazkiyah — Project Structure

Single repo, two deploys: FastAPI backend on Railway/Render, Next.js
frontend on Vercel. Supabase for Postgres + pgvector + (optionally)
file storage.

## Directory tree

```
amanah-tazkiyah/
│
├── README.md                          # high-level overview + setup
├── .gitignore
├── .env.example                       # template for both deploys
│
├── backend/                           # FastAPI + LangGraph
│   ├── pyproject.toml
│   ├── uv.lock                        # use uv for fast installs
│   ├── Dockerfile                     # for Railway/Render
│   ├── railway.toml                   # deploy config
│   ├── alembic.ini
│   │
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                    # FastAPI app factory + CORS
│   │   ├── config.py                  # Pydantic settings (env vars)
│   │   ├── deps.py                    # request-scoped dependencies
│   │   │
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── schema.py              # ← drop in schema.py from design
│   │   │   ├── db.py                  # SQLAlchemy ORM models
│   │   │   └── constants.py           # MECHANICAL_INFO_REQUEST_RULES, thresholds
│   │   │
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── campaigns.py           # POST/GET /campaigns, approve, reject, reassign
│   │   │   ├── info_requests.py       # draft, send, recall, respond
│   │   │   ├── documents.py           # upload, list, request-replacement
│   │   │   ├── clusters.py            # list, detail, batch-action
│   │   │   ├── queue.py               # /queue
│   │   │   ├── auto_decisions.py      # audit feed + sampling
│   │   │   ├── engine.py              # /engine/process, /engine/validate-response
│   │   │   ├── search.py              # similar-campaigns, jurisprudence
│   │   │   └── health.py
│   │   │
│   │   ├── engine/
│   │   │   ├── __init__.py
│   │   │   ├── orchestration.py       # ← drop in orchestration.py from design
│   │   │   ├── prompts.py             # all 9 module prompts as constants
│   │   │   ├── claude_client.py       # Anthropic SDK wrapper + structured outputs
│   │   │   ├── retrieval.py           # pgvector + structured-filter retrieval
│   │   │   ├── auto_execution.py      # the auto-approve / auto-reject / auto-send dispatcher
│   │   │   └── modules/
│   │   │       ├── __init__.py
│   │   │       ├── halal.py
│   │   │       ├── zakat.py
│   │   │       ├── trust.py
│   │   │       ├── quality.py
│   │   │       ├── cluster.py
│   │   │       ├── routing.py
│   │   │       ├── info_request_drafter.py
│   │   │       ├── info_response_validator.py
│   │   │       └── public_fields.py   # Haiku-based derivation
│   │   │
│   │   ├── db/
│   │   │   ├── __init__.py
│   │   │   ├── session.py             # SQLAlchemy async session
│   │   │   ├── migrations/            # alembic-managed
│   │   │   ├── seed.py                # load mock_data.json + jurisprudence corpus
│   │   │   └── repositories/          # query helpers per aggregate
│   │   │       ├── campaigns.py
│   │   │       ├── info_requests.py
│   │   │       └── ...
│   │   │
│   │   └── utils/
│   │       ├── logging.py             # structured logging
│   │       ├── cost.py                # token counting + cost tracking
│   │       └── tracing.py             # OpenTelemetry hooks (optional)
│   │
│   ├── data/
│   │   ├── mock_data.json             # ← drop in mock_data.json from design
│   │   └── jurisprudence/             # markdown files for the corpus
│   │       ├── tier1_launchgood/
│   │       │   ├── zakat_policy.md
│   │       │   ├── safety_standards.md
│   │       │   └── campaign_guidelines.md
│   │       ├── tier2_madhhabs/
│   │       │   ├── hanafi_zakat.md
│   │       │   ├── maliki_zakat.md
│   │       │   ├── shafii_zakat.md
│   │       │   ├── hanbali_zakat.md
│   │       │   └── comparative_summary.md
│   │       └── tier3_contemporary/
│   │           ├── qaradawi_fi_sabilillah.md
│   │           ├── amja_fatwas.md
│   │           └── yaqeen_zakat.md
│   │
│   ├── evals/
│   │   ├── __init__.py
│   │   ├── cases.py                   # expected outputs from eval_cases.md
│   │   ├── runner.py                  # runs cases, computes hard/soft scores
│   │   ├── llm_judge.py               # LLM-as-judge for prose fields
│   │   └── results/                   # versioned per engine_version
│   │
│   └── tests/
│       ├── __init__.py
│       ├── conftest.py
│       ├── test_api/
│       └── test_engine/
│
└── frontend/                          # Next.js 14 (App Router)
    ├── package.json
    ├── tsconfig.json
    ├── next.config.mjs
    ├── tailwind.config.ts
    ├── vercel.json
    │
    ├── app/
    │   ├── layout.tsx                 # global styles, font loading
    │   ├── globals.css                # CSS variables (the parchment palette)
    │   ├── page.tsx                   # landing / demo entry point
    │   │
    │   ├── organizer/
    │   │   ├── create/
    │   │   │   └── page.tsx           # the campaign create form
    │   │   ├── status/
    │   │   │   └── [campaignId]/
    │   │   │       └── page.tsx       # organizer status (mockup we built)
    │   │   └── info-request/
    │   │       └── [requestId]/
    │   │           └── page.tsx       # info request inbox / response form
    │   │
    │   ├── operator/
    │   │   ├── queue/
    │   │   │   └── page.tsx
    │   │   ├── campaign/
    │   │   │   └── [id]/
    │   │   │       ├── page.tsx       # detail view (mockup we built)
    │   │   │       └── info-request/
    │   │   │           └── page.tsx   # draft review (separate from auto-sent)
    │   │   ├── cluster/
    │   │   │   └── [id]/
    │   │   │       └── page.tsx       # crisis cluster view
    │   │   └── auto-decisions/
    │   │       └── page.tsx           # audit feed
    │   │
    │   └── api/                       # Next.js API routes (proxy to backend)
    │       └── [...path]/route.ts     # generic backend proxy
    │
    ├── components/
    │   ├── ui/                        # primitives
    │   │   ├── Button.tsx
    │   │   ├── Card.tsx
    │   │   ├── Badge.tsx
    │   │   └── Tooltip.tsx
    │   ├── Timeline.tsx               # shared between organizer & operator
    │   ├── DocCard.tsx                # the doc primitive
    │   ├── AssessmentCard.tsx         # engine assessment expander
    │   ├── ValidationCard.tsx         # response validation row
    │   ├── RoutingCard.tsx            # dark routing recommendation
    │   ├── StatusBanner.tsx           # alert pulse banner
    │   ├── ReassignDropdown.tsx
    │   └── FollowUpDraft.tsx
    │
    ├── lib/
    │   ├── api.ts                     # typed fetch wrappers per endpoint
    │   ├── types.ts                   # TypeScript mirrors of Pydantic models
    │   ├── format.ts                  # currency, time, percent formatting
    │   ├── labels.ts                  # schema enum → human label map
    │   └── demo.ts                    # demo seed pre-fill data
    │
    ├── styles/
    │   └── fonts.ts                   # Fraunces, Instrument Sans, JetBrains Mono
    │
    └── public/
        └── (static assets)
```

## Environment variables

`.env.example`:

```bash
# ─── Anthropic ─────────────────────────────────
ANTHROPIC_API_KEY=sk-ant-...
ANTHROPIC_MODEL_SONNET=claude-sonnet-4-5
ANTHROPIC_MODEL_HAIKU=claude-haiku-4-5-20251001

# ─── Database (Supabase) ───────────────────────
DATABASE_URL=postgresql://user:pass@host:5432/amanah_tazkiyah
SUPABASE_URL=https://project.supabase.co
SUPABASE_ANON_KEY=...
SUPABASE_SERVICE_ROLE_KEY=...

# ─── Embeddings ────────────────────────────────
# Either Anthropic-compatible or Voyage; pick one
VOYAGE_API_KEY=...
EMBEDDING_MODEL=voyage-3
EMBEDDING_DIMS=1024

# ─── Engine config ─────────────────────────────
ENGINE_VERSION=0.3.1
AUTO_ACTION_MIN_CONFIDENCE=0.90
AUTO_SEND_RECALL_MINUTES=30
MAX_AUTO_SENDS_PER_ORGANIZER_PER_DAY=1

# ─── Cost tracking ─────────────────────────────
LOG_TOKEN_COSTS=true

# ─── Frontend ──────────────────────────────────
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/v1
NEXT_PUBLIC_DEMO_MODE=true        # enables seed pre-fill buttons

# ─── Optional: email (mocked in demo) ──────────
RESEND_API_KEY=                    # leave blank to mock
ORGANIZER_EMAIL_FROM=team@amanahtazkiyah.com
```

## Setup commands

```bash
# Initial setup (once)
git clone <repo> amanah-tazkiyah
cd amanah-tazkiyah
cp .env.example .env
# Edit .env with real values

# Backend
cd backend
uv venv && source .venv/bin/activate
uv pip install -e ".[dev]"
alembic upgrade head
python -m app.db.seed                  # loads mock_data.json + corpus

# Run backend
uvicorn app.main:app --reload --port 8000

# Frontend (in another terminal)
cd ../frontend
pnpm install
pnpm dev                               # localhost:3000
```

## Backend dependencies (`pyproject.toml` essentials)

```toml
[project]
name = "amanah-tazkiyah-backend"
requires-python = ">=3.12"
dependencies = [
  "fastapi>=0.115",
  "uvicorn[standard]>=0.32",
  "pydantic>=2.9",
  "pydantic-settings>=2.6",
  "sqlalchemy[asyncio]>=2.0",
  "asyncpg>=0.30",
  "alembic>=1.13",
  "pgvector>=0.3",
  "anthropic>=0.39",
  "langgraph>=0.2",
  "voyageai>=0.2",
  "httpx>=0.27",
  "python-multipart>=0.0.12",        # for uploads
  "structlog>=24.4",
]

[project.optional-dependencies]
dev = ["pytest", "pytest-asyncio", "ruff", "pyright"]
```

## Frontend dependencies (`package.json` essentials)

```json
{
  "dependencies": {
    "next": "^14.2.0",
    "react": "^18.3.0",
    "react-dom": "^18.3.0",
    "@tanstack/react-query": "^5.59.0",
    "zod": "^3.23.0",
    "date-fns": "^4.1.0",
    "clsx": "^2.1.0"
  },
  "devDependencies": {
    "typescript": "^5.6.0",
    "tailwindcss": "^3.4.0",
    "@types/react": "^18.3.0"
  }
}
```

Deliberately minimal. No component library — we already have a design
system. No state management beyond React Query for server cache.

## Deploy commands

```bash
# Backend (Railway)
railway login
railway link
railway up                              # deploys backend/

# Frontend (Vercel)
cd frontend
vercel --prod                           # first time, configures project
# subsequent deploys: vercel --prod

# Database migrations
railway run alembic upgrade head        # remote migration
```

## Build order recommendation

**Day 1 morning (4 hrs):**
1. `cd backend && uv venv && install deps`
2. Drop in `schema.py` and `mock_data.json`
3. Initialize Alembic, apply `schema.sql` as the initial migration
4. Wire `/health` endpoint + basic FastAPI app
5. Build `engine/claude_client.py` with structured-output wrapper
6. Build first engine module (`halal.py`) end-to-end with prompts.py
7. Run on C001 from mock data, verify output matches eval

**Day 1 afternoon (4 hrs):**
8. Build remaining 4 Phase-1 modules
9. Build LangGraph orchestration with parallel Phase 1 → synthesizer
10. Build `routing.py` and `info_request_drafter.py`
11. Wire `POST /campaigns` end-to-end
12. Run all 3 eval cases, iterate prompts until hard-correctness passes

**Day 2 morning (4 hrs):**
13. `cd frontend && pnpm create next-app`
14. Set up CSS variables, fonts, base layout
15. Port DocCard, Timeline, AssessmentCard from mockups to components
16. Build `/organizer/create` form with demo pre-fill buttons
17. Build `/organizer/status/[id]` page

**Day 2 afternoon (4 hrs):**
18. Build `/operator/queue` page
19. Build `/operator/campaign/[id]` detail page
20. Wire end-to-end: submit campaign → engine runs → operator sees in queue
21. Build info-request response flow for organizer
22. Build `/operator/cluster/[id]` (cluster view)

**Day 3 morning (2-3 hrs):**
23. Polish pass on styling
24. Deploy backend (Railway) + frontend (Vercel)
25. Record 5-minute walkthrough video
26. Write PDF cover letter linking demo + video + architecture diagram

## What you skip for the prototype

- Real auth (FastAPI deps return a hardcoded operator/organizer)
- Real email sending (RESEND_API_KEY blank = log only)
- Real file storage (mock with local filesystem or Supabase storage if trivial)
- Real OCR (mock document extraction with hardcoded summaries from mock_data)
- Cluster re-computation on new campaign arrival (precompute cluster view from seed)
- Multi-tenant org structure
- Rate limiting
- Comprehensive test coverage (just the 3 eval cases as integration tests)

## Watch out for

- **Anthropic structured outputs with deeply nested Pydantic** sometimes fails on the first call for very complex schemas. If `ZakatAssessment` returns malformed JSON, split it into two prompts: one for the binary verdict, one for the per-madhhab breakdown.
- **pgvector ivfflat indexes need data to be useful** — the index quality depends on having ~10x the lists count as rows. With ~30 jurisprudence chunks, brute-force search will be faster than the index. Drop the ivfflat index until you have 200+ chunks.
- **Supabase free tier has connection limits** — use connection pooling (asyncpg's built-in pool) and close sessions after each request.
- **Streaming responses from Anthropic** save first-token latency but add complexity to structured output parsing. For an internal-tool prototype, skip streaming; just await the full response.
