# CLAUDE.md

Working context for Claude Code building **Amanah Tazkiyah**.
Last updated: 2026-05-21. Engine version: 0.3.1.

---

## What this is

Amanah Tazkiyah is an AI campaign-intelligence engine being built as
Zuhair's submission for LaunchGood's Applied AI Engineer role. It
augments LaunchGood's fundraiser review process — running nine
parallel-and-synthesized assessment modules on every campaign at
intake, taking autonomous action on mechanical/policy-determined
cases (auto-approve verified partners, auto-reject sanctions hits,
auto-send mechanical info requests), and reserving the human queue
for the cases that genuinely need judgment.

The pitch in one line: *engine acts on the clear cases; humans see
only what needs them; every claim is traceable.*

**Deliverable for the submission:** deployed prototype + 5-min walkthrough
video + PDF cover letter. Backend on Railway, frontend on Vercel. Demo
must run live on 12 mock campaigns. Three eval cases must pass hard-
correctness checks.

**Timeline:** roughly 14 hours of focused build time across 2.5 days.

---

## Quick start (first hour)

```bash
# Repo layout assumes you cloned into ./amanah-tazkiyah
cd backend

# Python 3.12+, uv for installs
uv venv && source .venv/bin/activate
uv pip install -e ".[dev]"

# Copy design artifacts into backend
cp ../design/schema.py app/models/schema.py
cp ../design/orchestration.py app/engine/orchestration.py
cp ../design/mock_data.json data/mock_data.json
# Engine prompts go into app/engine/prompts.py as Python constants

# Set up DB
cp ../.env.example .env  # fill in ANTHROPIC_API_KEY, DATABASE_URL, VOYAGE_API_KEY
alembic init alembic
# Convert schema.sql into the initial alembic migration
alembic upgrade head
python -m app.db.seed   # loads mock_data.json + jurisprudence corpus

# Health check
uvicorn app.main:app --reload --port 8000
curl localhost:8000/v1/health   # {"status": "ok", "engine_version": "0.3.1"}
```

**First real test:** run the halal module against C001 (Karachi medical
fundraiser) and verify the output matches the expected assessment in
`eval_cases.md`. If that passes, the wiring works and you can scale to
the other modules.

---

## Design artifacts (already produced; this is your source of truth)

All in `./design/` at repo root. Read these first; they encode every
decision made in the design session and answer most "how should X
work?" questions.

| File | What it is | When to read |
|------|------------|--------------|
| `schema.py` | Pydantic models for every input, output, and assessment | Before touching any engine code |
| `schema.sql` | Postgres + pgvector schema, 15 tables, indexes, enums | Before writing the initial alembic migration |
| `orchestration.py` | Complete LangGraph pipeline — Phase 1 parallel, Phase 2 synth, Phase 3 conditional drafter, auto-execute dispatcher | Before wiring the engine entry points |
| `engine_prompts.md` | All 9 module prompts ready to drop into Anthropic API calls | Before implementing each module |
| `mock_data.json` | 12 campaigns, 12 organizers, 10 verified charity partners, 8 sanctions regions, auto-execution thresholds | Before seeding the DB |
| `eval_cases.md` | 3 hand-graded test cases (C001, C006, C008, C002) with full expected outputs and rubrics | Before validating engine outputs |
| `jurisprudence_corpus.md` | 25 fiqh + policy sources tiered by authority; ~16 in the prototype subset | Before building the jurisprudence chunker / ingestor |
| `api_spec.md` | ~20 FastAPI endpoints with request/response shapes | Before implementing each endpoint |
| `project_structure.md` | Directory tree, deps, env vars, deploy commands, 2.5-day build order | Anytime you're unsure where a file should live |
| `ui_architecture.md` | Stack, screen-by-screen breakdown, demo script beats | Before building each frontend page |
| `operator_mockup.html` | Reference design for operator surface (campaign detail view, post-response state) | Before building `/operator/campaign/[id]/page.tsx` |
| `organizer_status.html` | Reference design for organizer surface (status timeline + documents) | Before building `/organizer/status/[campaignId]/page.tsx` |
| `architecture.html` | Closing slide for video / first page of PDF cover letter | Near submission time |

When in doubt, the design artifacts win over training-data instinct.
They were made with real LaunchGood research (the actual intake flow,
SLA policy, and Zakat Policy at launchgood.com/zakatpolicy).

---

## Non-negotiable design principles

These were established in the design session and must not drift during
implementation. If a code path seems to violate one of these, **stop
and ask before continuing.**

1. **Engine never sends autonomously without auto-send eligibility.**
   A `PendingInfoRequest` only auto-sends when:
   - All triggering rules are in `MECHANICAL_INFO_REQUEST_RULES` (the
     frozenset in `schema.py`)
   - All Phase 1 module confidences ≥ `AUTO_ACTION_MIN_CONFIDENCE` (0.90)
   - Not in an active cluster (cluster sends go to operator for batch action)
   - Organizer hasn't already received an auto-send today
   Otherwise the human is sender of record. `orchestration.py` includes
   a defense-in-depth post-check on the drafter's `auto_send_eligible`
   — don't remove it.

2. **Zakat verification authority always remains with LaunchGood's
   Zakat Team.** The engine outputs a recommendation with reasoning
   and citations. It never outputs a verdict. UI labels reflect this
   ("zakat assessment" / "recommendation" — never "approved for zakat").

3. **Engine defers to LG policy when classical fiqh disagrees.**
   When the zakat module retrieves both `lg-zakat-policy-2025-02-24`
   and classical madhhab references and they conflict, the prompt
   instructs Sonnet to follow LG policy and note the divergence in
   the reasoning field.

4. **Public-facing fields are derived, never separately reasoned.**
   `public_summary`, `public_zakat_badge_eligible`, `public_donor_toggles`
   come from the Haiku-based `public_fields` module after Sonnet has
   completed all assessments. They are functions of the underlying
   assessments, never independent calls. This prevents drift between
   what the engine "decided" and what donors see.

5. **Mixed-eligibility detection converts rejection into rewrite
   suggestion.** This is the highest-leverage demo capability — see
   C002 in `eval_cases.md`. The content quality module's
   `template_wording_suggestion` field must produce text using LG's
   exact "Your generosity will go where it's most needed" template
   pattern. Don't soften this; the wording matters.

6. **Single artifact per campaign:** `CampaignIntelligenceRecord`.
   All engine output goes into this one structure. Endpoints return
   the record (plus its related child entities — documents, info
   requests, etc.). Don't add side-channel state.

7. **Every claim is traceable.** Citations on every assessment field.
   Field updates logged with provenance. Auto-decisions sampled in
   `auto_decision_audit` for spot-check. If a code path produces an
   assessment without citations, it's wrong.

---

## The nine modules

All in `app/engine/modules/`. Each exposes an async `run()` function
that takes the relevant intake/context and returns its Pydantic model.
Prompts are constants in `app/engine/prompts.py`. Concurrency happens
in `orchestration.py`.

### Phase 1 — parallel, ~2.4s wall clock (Sonnet 4.5)
- `halal.py` → `HalalAssessment` — cause-level halal screening
- `zakat.py` → `ZakatAssessment` — LG policy + madhhab citations (heaviest module; pins full Zakat Policy)
- `trust.py` → `TrustAssessment` — fraud signals + sanctions screening + organizer history
- `quality.py` → `ContentQuality` — completeness + mixed-eligibility detection
- `cluster.py` → `ClusterAnalysis` — crisis-surge dedup + similarity

### Phase 2 — synthesizer (Sonnet 4.5)
- `routing.py` → `RoutingRecommendation` — reads all Phase 1 outputs;
  two-step decision: auto-execute check first (auto-approve/auto-reject/
  auto-send), then standard routing tree if no auto-execute path

### Phase 3 — conditional (Sonnet 4.5)
- `info_request_drafter.py` → `PendingInfoRequest` — runs when routing
  action is `draft_info_request` or `auto_info_request_sent`

### Response-time validation (Sonnet 4.5)
- `info_response_validator.py` → `InfoResponse` — runs when organizer
  submits a response; produces per-item validation + field updates +
  optional follow-up draft

### Public-field derivation (Haiku 4.5)
- `public_fields.py` — derives donor-facing summary, badge eligibility,
  toggle eligibility from the completed assessments

---

## Conventions

### Python (backend)
- Python 3.12+
- `uv` for dep management, not pip directly
- `async`/`await` throughout — every DB query, every Claude call,
  every endpoint
- `structlog` for logging with structured key-value pairs
- Type hints on every function signature. Pydantic for boundaries
  (intake, response models, internal assessments). Plain dicts only
  where Pydantic adds no value.
- One module per file under `app/engine/modules/`. No "utils" dumping ground.
- Test files mirror source: `tests/test_engine/test_halal.py` for
  `app/engine/modules/halal.py`
- For database: SQLAlchemy 2.0 async, asyncpg driver, Alembic for migrations

### TypeScript (frontend)
- Next.js 14 App Router
- `pnpm`, not npm
- React Server Components by default; `'use client'` only when
  needed (interactivity, hooks)
- React Query (`@tanstack/react-query`) for server cache; no other
  state management
- No UI component library. The mockups establish the design system
  (Fraunces + Instrument Sans + JetBrains Mono, parchment palette).
  Build primitives in `components/ui/` from scratch.
- Tailwind for utility classes; CSS variables in `globals.css` for
  the palette
- Zod for runtime validation at API boundaries; TypeScript types
  mirror Pydantic models in `lib/types.ts`

### Models and pricing
- Reasoning: `claude-sonnet-4-5`
- Derivation: `claude-haiku-4-5-20251001`
- Embeddings: `voyage-3` (1024 dims) — both jurisprudence chunks
  and campaign embeddings
- Engine cost budget: ~$0.15 per campaign full lifecycle. If actual
  costs exceed $0.30, audit prompt sizes (especially zakat).

### Database conventions
- JSONB for nested assessments (halal, zakat, trust, quality, cluster,
  routing on `intelligence_records`). One row per campaign.
- Functional indexes on JSONB for common queries (see schema.sql)
- Proper tables for entities with independent lifecycles: info_requests,
  documents, decisions, reassignment_events
- All FKs with `ON DELETE CASCADE` for campaign-owned rows
- Timestamps: TIMESTAMPTZ, never naive

---

## Build order (2.5 days)

### Day 1 morning — backend scaffold + first module
1. `cd backend && uv venv && uv pip install -e ".[dev]"`
2. Drop in `schema.py`, `mock_data.json`
3. Convert `schema.sql` to initial Alembic migration, apply
4. Wire `/health` endpoint, confirm FastAPI app starts
5. Build `app/engine/claude_client.py` — Anthropic SDK wrapper with
   structured-output helper that takes a Pydantic class and returns
   a validated instance
6. Build `app/engine/modules/halal.py` end-to-end with the prompt
   from `engine_prompts.md`
7. Run on C001 mock intake, compare output to `eval_cases.md`

**Stop here and confirm the pattern works before scaling.** If C001
halal assessment doesn't match expectations, debug now — every other
module follows the same shape.

### Day 1 afternoon — remaining engine
8. Build remaining Phase 1 modules: zakat, trust, quality, cluster
   (zakat is hardest; allocate the most time)
9. Build `app/engine/retrieval.py` — pgvector queries + structured
   filter on metadata (madhhab, tier, applies_to_categories)
10. Ingest jurisprudence corpus: load markdown from `data/jurisprudence/`,
    chunk by section, embed with Voyage, store in `jurisprudence_chunks`
11. Wire LangGraph from `orchestration.py`
12. Build `routing.py` and `info_request_drafter.py`
13. Build `auto_execution.py` — the dispatcher for auto-approve/
    auto-reject/auto-send actions
14. Wire `POST /campaigns` end-to-end
15. Run all 3 eval cases (C001, C006, C008, C002), iterate prompts
    until hard-correctness passes

### Day 2 morning — frontend foundation
16. `cd frontend && pnpm create next-app`
17. Set up CSS variables, fonts (Fraunces / Instrument Sans / JetBrains
    Mono), base layout matching the mockups
18. Port primitives from mockups to components: `DocCard`, `Timeline`,
    `AssessmentCard`, `ValidationCard`, `RoutingCard`, `StatusBanner`,
    `ReassignDropdown`, `FollowUpDraft`
19. Build `lib/api.ts` (typed fetch wrappers) and `lib/types.ts`
    (TypeScript mirrors of Pydantic models)
20. Build `lib/labels.ts` — the enum-to-human-label map (this is
    critical; no underscores reach the user)
21. Build `/organizer/create` with demo pre-fill buttons (one button
    per mock campaign for fast demo recording)
22. Build `/organizer/status/[id]` page from the mockup

### Day 2 afternoon — operator surfaces + wire-up
23. Build `/operator/queue` page with priority sections + crisis
    cluster banner
24. Build `/operator/campaign/[id]` detail page from the mockup
25. Wire end-to-end: submit campaign → engine runs → operator sees
    in queue → operator opens campaign → engine analysis visible
26. Build organizer info-request response flow (`/organizer/info-request/[id]`)
27. Build `/operator/cluster/[id]` view
28. Build `/operator/auto-decisions` audit feed

### Day 3 morning — polish, deploy, ship
29. Visual polish pass across all surfaces
30. Deploy backend to Railway: `railway up` in `backend/`
31. Deploy frontend to Vercel: `vercel --prod` in `frontend/`
32. Smoke-test the deployed version
33. Record 5-minute walkthrough video (script in `ui_architecture.md`)
34. Write PDF cover letter; assemble submission package

---

## What to skip (explicitly out of scope)

The prototype runs in demo mode; production-readiness is not the bar.
Don't spend time on:

- **Real auth.** FastAPI deps return a hardcoded operator/organizer.
- **Real email.** Set `RESEND_API_KEY` blank → log the email body to
  console. Show the "sent" email as a mockup in the demo video.
- **Real OCR.** Document extraction is mocked: the `extracted_summary`
  for each document in `mock_data.json` is precomputed. The validator
  module references these summaries, not actual file content.
- **Real file storage.** Local filesystem or Supabase storage if
  trivial. Don't set up S3.
- **Real cluster recomputation.** Precompute the Gaza cluster view
  from the seed data; new submissions don't need to update the
  cluster in real time for the demo.
- **Multi-tenancy.** Single-tenant.
- **Rate limiting.** Skip.
- **Comprehensive test coverage.** The 3 eval cases serve as the
  integration test suite. Unit tests only for utility functions where
  TDD would actually help.
- **Streaming Anthropic responses.** Adds parsing complexity for
  structured outputs. Just await full responses.
- **Real-time updates.** Polling on the operator queue is fine; no
  WebSocket / SSE.

---

## Known gotchas (in priority order)

1. **Anthropic structured outputs with deeply nested Pydantic can
   fail.** `ZakatAssessment` has the deepest nesting (
   `madhhab_breakdown` with per-school assessments + per-citation
   sources). If first calls return malformed JSON, split it into two
   prompts: one for the binary verdict + LG donor toggles, one for
   the per-madhhab breakdown. The schema is structured to allow this
   split cleanly.

2. **pgvector ivfflat indexes need data to be useful.** Index quality
   depends on ~10x the `lists` count as rows. With ~30 jurisprudence
   chunks, brute-force search is faster than the index. **Drop the
   ivfflat index until you have 200+ chunks** — see the `CREATE INDEX`
   on `idx_jurisprudence_embedding` in schema.sql. Either remove or
   recreate with `WITH (lists = 5)` for small datasets.

3. **Supabase free-tier connection limits are tight.** Use asyncpg's
   built-in pool; close sessions after each request. If you see
   "too many connections" errors, audit session lifecycle in
   `app/db/session.py`.

4. **Phase 1 wall clock is bounded by the zakat module** because of
   the pinned Zakat Policy in the prompt. Aggressive prompt caching
   on the policy block helps significantly. Target ~2.4s; 5-7s is
   realistic without cache hits.

5. **The drafter's `auto_send_eligible` flag is sanity-checked in
   `orchestration.py:draft_info_request()`.** Don't bypass this check
   even if it seems redundant — it's the gate against prompt drift.
   The constants in `schema.py` are the source of truth.

6. **Field updates from `InfoResponse.items_received` use dotted paths**
   like `"trust.beneficiary_verification"`. The `_apply_record_updates`
   helper in `orchestration.py` handles the nesting. If you change the
   record shape, update both schema.py and that helper.

7. **The mock data file is the seed; don't edit it once seeded.**
   If you need new campaigns for testing, add them via the API
   so they go through the engine properly.

---

## When you're stuck

**Engine output doesn't match expected:** look at the eval case in
`eval_cases.md`. The expected output has the exact field-by-field
result. Diff your output against it.

**Don't know where a file goes:** see `project_structure.md`.

**Don't know what an endpoint should return:** see `api_spec.md`.

**Don't know what a screen should look like:** open the relevant
`*_mockup.html` in a browser. The mockups are the spec.

**Don't know how a flow connects backend to frontend:** see the
"Data flow" section in `ui_architecture.md`.

**Schema enum value doesn't have a human label:** add to
`frontend/lib/labels.ts`. No raw schema values reach the user.

**An assessment seems to need a feature not in the schema:** the
schema is the contract. Either you're missing context (re-read the
relevant module prompt in `engine_prompts.md`) or there's a real gap
— flag to Zuhair before changing the schema.

**Auto-execute logic seems wrong:** re-read principles 1-7 above.
The auto-action behavior is the most carefully designed part; it's
also the easiest to break by adding "helpful" exceptions.

---

## Voice for the operator surface

The operator surface is editorial-operational. Confident, calm, no
exclamation points, no AI-product-marketing voice. The engine is a
colleague who did good work and is handing it off, not a chatbot.
Reference points: Stripe Dashboard editorial energy, Linear's
restraint, with serif display type instead of sans.

Examples that fit:
- "Engine validated 3 of 4 items · one follow-up drafted"
- "High-severity fraud signal cleared by verified partner attestation"
- "Auto info request resolved the primary fraud signal"

Examples that don't fit:
- "🎉 Great news! The engine has analyzed your campaign!"
- "Click here to learn more about our AI-powered review!"
- Anything with the word "powered"

---

## Voice for the organizer surface

The organizer surface is warm and reassuring. The organizer often
submitted under stress (Gaza family, dying parent, eviction notice).
The product's job is to make them feel held, not interrogated.

Examples that fit:
- "We received everything — we're with you"
- "Verified" / "Almost there" (instead of "satisfies" / "partial")
- "We'll be back to you within the hour"
- "As-salamu alaykum, Yusuf —"

Examples that don't fit:
- "Your submission is currently under engine analysis"
- Any technical jargon
- Any uncertainty about what happens next ("we'll get back to you
  when we can")

---

## Demo flow (what the 5-minute video shows)

The demo is the deliverable. Build toward this exact flow.

1. **0:00–0:30** — Land on operator queue. 23 actionable items, Gaza
   crisis cluster banner at top with 28 campaigns and a "review
   together" call-to-action.

2. **0:30–1:30** — Click into Gaza cluster. Show 4 verified-partner
   campaigns (auto-approved), 4 likely consolidation candidates (with
   partner suggestions drafted), 2 likely duplicates, 4 awaiting
   organizer info (auto-sent already). "Batch action" → send all 4
   partner suggestions at once.

3. **1:30–2:30** — Back to queue. Click C008 (personal Gaza fundraiser).
   Show the lifecycle timeline — engine already auto-sent an info
   request; organizer already responded; engine validated; this is
   the operator's first touch on the campaign. Trust score moved from
   0.45 to 0.78. One partial item; follow-up drafted.

4. **2:30–3:00** — Operator approves the partial → campaign goes live.

5. **3:00–3:45** — Cut to C002 (Detroit masjid). Show mixed-eligibility
   detection: engine identified that $130K masjid construction +
   $50K youth program have different zakat eligibility under LG
   policy. Engine drafted a single message offering the LG template
   wording fix — donor toggle separation, no rejection. Operator
   approves the suggestion.

6. **3:45–4:30** — Cut to auto-decisions audit feed. Show 142
   auto-executed actions today; 14 sampled for spot-check; reviewer
   concurrence rate.

7. **4:30–5:00** — Architecture diagram (`architecture.html`). Three
   principles. Close.

---

## Submission checklist

Before submitting:

- [ ] Demo deploys successfully and runs without errors on all 12
      mock campaigns
- [ ] All 3 eval cases pass hard-correctness checks
- [ ] 5-minute video recorded, edited, uploaded (Loom or YouTube unlisted)
- [ ] PDF cover letter written with links to: live demo, video,
      architecture diagram, GitHub repo
- [ ] Auto-execution behavior demonstrated in video (not just claimed)
- [ ] Mixed-eligibility template suggestion demonstrated in video
- [ ] Crisis cluster batch action demonstrated in video
- [ ] Engine cost figure (~$0.15/campaign) verified against real runs
- [ ] Phase 1 wall clock latency measured and reported
- [ ] All schema underscores humanized in the UI (`labels.ts` complete)
- [ ] Both surfaces wear "Amanah Tazkiyah" wordmark consistently
- [ ] LaunchGood is referenced as the customer context, never as the
      brand on the surfaces

---

## Contact

This is Zuhair's project. Direct him on architecture questions,
non-negotiables, or anything that affects the submission framing.
For implementation choices that don't touch the principles above,
default to the design artifacts and exercise good judgment.

Bismillah. Ship it.
