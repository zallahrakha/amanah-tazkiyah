-- ============================================================
-- Amanah Tazkiyah — Database schema
-- PostgreSQL + pgvector
-- Supabase-compatible
--
-- Design decisions:
-- * Assessments (halal, zakat, trust, quality, cluster) stored as
--   JSONB on intelligence_records — matches Pydantic 1:1, avoids
--   5 joins on every read. Trade-off: less queryable. Acceptable
--   for prototype; would normalize for production analytics.
-- * info_requests, info_request_items, info_responses, received_items
--   are proper tables because they're queried independently.
-- * documents is its own table because doc lifecycle (upload, verify,
--   replace) needs first-class state.
-- * decision_log captures every state transition for audit.
-- * pgvector for jurisprudence_chunks and campaign_embeddings.
-- ============================================================

CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_trgm;          -- fuzzy text search
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";


-- ─── Enums ──────────────────────────────────────────────────

CREATE TYPE fundraiser_type AS ENUM (
  'personal', 'organization', 'existing_charity'
);

CREATE TYPE supported_currency AS ENUM (
  'USD', 'AUD', 'CAD', 'SGD', 'NZD', 'GBP', 'EUR', 'MYR'
);

CREATE TYPE campaign_state AS ENUM (
  'submitted',
  'engine_analyzing',
  'auto_approved',
  'auto_rejected',
  'awaiting_organizer_info_auto_sent',
  'awaiting_operator_draft_review',
  'awaiting_organizer_info_human_sent',
  'response_received_validating',
  'awaiting_operator_decision',
  'awaiting_operator_review',
  'awaiting_payments_compliance',
  'awaiting_zakat_team',
  'awaiting_senior_scholar',
  'approved',
  'rejected'
);

CREATE TYPE routing_action AS ENUM (
  'auto_approved', 'auto_rejected', 'auto_info_request_sent',
  'standard_review', 'expedited_review', 'high_risk_review',
  'senior_scholar_review', 'zakat_team_review',
  'payments_compliance_review', 'draft_info_request', 'reject'
);

CREATE TYPE assigned_team AS ENUM (
  'engine_autonomous',
  'trust_safety_standard',
  'trust_safety_high_risk',
  'zakat_experts_team',
  'payments_compliance',
  'senior_scholar_panel',
  'awaiting_organizer'
);

CREATE TYPE priority_level AS ENUM ('low', 'medium', 'high', 'urgent');

CREATE TYPE document_status AS ENUM (
  'uploaded', 'verified', 'replacement_requested',
  'rejected', 'archived'
);

CREATE TYPE info_request_item_type AS ENUM (
  'organizer_id_doc',
  'charity_partner_attestation',
  'next_of_kin_attestation',
  'next_of_kin_id',
  'beneficiary_country',
  'beneficiary_count_and_profile',
  'medical_loan_amount',
  'dawah_target_audience',
  'organization_registration_doc',
  'prior_work_evidence_high_risk_area',
  'fund_distribution_breakdown',
  'mixed_eligibility_wording_revision',
  'category_reclassification',
  'sales_report',
  'active_website_evidence',
  'active_social_evidence'
);

CREATE TYPE validation_status AS ENUM (
  'satisfies', 'partial', 'insufficient', 'wrong_type'
);


-- ─── Organizers ─────────────────────────────────────────────

CREATE TABLE organizers (
  id              TEXT PRIMARY KEY,                     -- e.g., ORG_001
  name            TEXT NOT NULL,
  email           TEXT NOT NULL UNIQUE,
  type            fundraiser_type NOT NULL,
  country         CHAR(2) NOT NULL,                     -- ISO 3166-1 alpha-2
  registration_number TEXT,
  registry        TEXT,
  joined_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  prior_campaigns INT NOT NULL DEFAULT 0,
  successful_payouts INT NOT NULL DEFAULT 0,
  refund_disputes INT NOT NULL DEFAULT 0,
  total_raised_usd NUMERIC(12, 2) NOT NULL DEFAULT 0,
  trust_score_baseline NUMERIC(3, 2) NOT NULL DEFAULT 0.50,
  tags            TEXT[] NOT NULL DEFAULT '{}',
  partner_corridors_approved TEXT[] NOT NULL DEFAULT '{}',
  dispute_notes   TEXT,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_organizers_email ON organizers(email);
CREATE INDEX idx_organizers_type ON organizers(type);
CREATE INDEX idx_organizers_trust_score ON organizers(trust_score_baseline);


-- ─── Campaigns (intake snapshot) ────────────────────────────

CREATE TABLE campaigns (
  campaign_id     TEXT PRIMARY KEY,                     -- e.g., C001
  organizer_id    TEXT NOT NULL REFERENCES organizers(id),
  submitted_at    TIMESTAMPTZ NOT NULL,

  fundraiser_type fundraiser_type NOT NULL,
  bank_country    CHAR(2) NOT NULL,
  location_of_impact TEXT NOT NULL,

  goal_amount     NUMERIC(12, 2) NOT NULL,
  currency        supported_currency NOT NULL,
  title           VARCHAR(100) NOT NULL,
  tagline         VARCHAR(160) NOT NULL,
  category        TEXT NOT NULL,
  end_date        TIMESTAMPTZ NOT NULL,
  feature_image_url TEXT,

  story           JSONB NOT NULL,                       -- StorySections
  zakat_requested BOOLEAN NOT NULL DEFAULT FALSE,
  requested_zakat_category TEXT,
  zakat_funds_use_description TEXT,

  organization_registration_doc_url TEXT,
  organization_website TEXT,
  organization_social_links TEXT[] NOT NULL DEFAULT '{}',

  next_of_kin_attestation_url TEXT,
  next_of_kin_id_url TEXT,
  charity_partner_id TEXT,                              -- references charity_registry.id

  expedited_review_requested BOOLEAN NOT NULL DEFAULT FALSE,

  -- Mutable campaign state, kept in sync with intelligence_records.state
  state           campaign_state NOT NULL DEFAULT 'submitted',
  state_updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_campaigns_organizer ON campaigns(organizer_id);
CREATE INDEX idx_campaigns_state ON campaigns(state);
CREATE INDEX idx_campaigns_submitted ON campaigns(submitted_at);
CREATE INDEX idx_campaigns_country_impact ON campaigns(location_of_impact);
CREATE INDEX idx_campaigns_zakat_requested ON campaigns(zakat_requested) WHERE zakat_requested = TRUE;


-- ─── Intelligence Records (one per campaign) ────────────────

CREATE TABLE intelligence_records (
  campaign_id     TEXT PRIMARY KEY REFERENCES campaigns(campaign_id) ON DELETE CASCADE,
  generated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  engine_version  TEXT NOT NULL,

  state           campaign_state NOT NULL,
  state_updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

  -- Assessments as JSONB (matches Pydantic 1:1)
  halal           JSONB NOT NULL,                       -- HalalAssessment
  zakat           JSONB NOT NULL,                       -- ZakatAssessment
  trust           JSONB NOT NULL,                       -- TrustAssessment
  quality         JSONB NOT NULL,                       -- ContentQuality
  cluster         JSONB NOT NULL,                       -- ClusterAnalysis
  routing         JSONB NOT NULL,                       -- RoutingRecommendation

  -- Public derived fields
  public_summary  TEXT NOT NULL,
  public_zakat_badge_eligible BOOLEAN NOT NULL DEFAULT FALSE,
  public_donor_toggles TEXT[] NOT NULL DEFAULT '{}',

  -- Audit
  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_records_state ON intelligence_records(state);
-- Functional indexes on JSONB for common queries
CREATE INDEX idx_records_routing_action ON intelligence_records((routing->>'action'));
CREATE INDEX idx_records_assigned_team ON intelligence_records((routing->>'assigned_team'));
CREATE INDEX idx_records_priority ON intelligence_records((routing->>'priority'));
CREATE INDEX idx_records_auto_executable ON intelligence_records(((routing->>'auto_executable')::boolean));
CREATE INDEX idx_records_trust_score ON intelligence_records(((trust->>'organizer_trust_score')::numeric));
CREATE INDEX idx_records_cluster ON intelligence_records((cluster->>'cluster_id')) WHERE cluster->>'cluster_id' IS NOT NULL;


-- ─── Info Requests ──────────────────────────────────────────

CREATE TABLE info_requests (
  request_id      TEXT PRIMARY KEY,                     -- e.g., C008-IR-001
  campaign_id     TEXT NOT NULL REFERENCES campaigns(campaign_id) ON DELETE CASCADE,
  triggered_by_rules TEXT[] NOT NULL,
  draft_message   TEXT NOT NULL,
  estimated_review_time_saved_hours NUMERIC(5, 2),

  auto_send_eligible BOOLEAN NOT NULL DEFAULT FALSE,
  auto_send_reasoning TEXT,
  auto_sent_at    TIMESTAMPTZ,
  recall_deadline TIMESTAMPTZ,

  is_followup     BOOLEAN NOT NULL DEFAULT FALSE,
  parent_request_id TEXT REFERENCES info_requests(request_id),

  -- Lifecycle
  drafted_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  sent_at         TIMESTAMPTZ,                          -- when actually sent (auto or operator)
  sent_by         TEXT,                                  -- 'engine' or operator_id
  recalled_at     TIMESTAMPTZ,
  responded_at    TIMESTAMPTZ,

  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_info_requests_campaign ON info_requests(campaign_id);
CREATE INDEX idx_info_requests_sent_at ON info_requests(sent_at);
CREATE INDEX idx_info_requests_auto_send ON info_requests(auto_send_eligible) WHERE auto_send_eligible = TRUE;


CREATE TABLE info_request_items (
  id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  request_id      TEXT NOT NULL REFERENCES info_requests(request_id) ON DELETE CASCADE,
  position        INT NOT NULL,
  item_type       info_request_item_type NOT NULL,
  description     TEXT NOT NULL,
  why_needed      TEXT NOT NULL,
  accepts_formats TEXT[] NOT NULL,
  required        BOOLEAN NOT NULL DEFAULT TRUE,

  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (request_id, position)
);

CREATE INDEX idx_info_request_items_request ON info_request_items(request_id);


-- ─── Info Responses ─────────────────────────────────────────

CREATE TABLE info_responses (
  id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  request_id      TEXT NOT NULL UNIQUE REFERENCES info_requests(request_id) ON DELETE CASCADE,
  campaign_id     TEXT NOT NULL REFERENCES campaigns(campaign_id) ON DELETE CASCADE,
  submitted_at    TIMESTAMPTZ NOT NULL,
  organizer_message TEXT,
  overall_status  TEXT NOT NULL,                        -- 'complete' | 'partial' | 'still_insufficient'

  validated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  validator_engine_version TEXT NOT NULL,

  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_info_responses_campaign ON info_responses(campaign_id);


CREATE TABLE received_items (
  id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  response_id     UUID NOT NULL REFERENCES info_responses(id) ON DELETE CASCADE,
  request_item_id UUID REFERENCES info_request_items(id),
  item_type       info_request_item_type NOT NULL,
  content_summary TEXT NOT NULL,
  validation_status validation_status NOT NULL,
  validation_reasoning TEXT NOT NULL,
  record_field_updates JSONB NOT NULL DEFAULT '{}',

  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_received_items_response ON received_items(response_id);
CREATE INDEX idx_received_items_status ON received_items(validation_status);


-- ─── Documents ──────────────────────────────────────────────

CREATE TABLE documents (
  id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  campaign_id     TEXT NOT NULL REFERENCES campaigns(campaign_id) ON DELETE CASCADE,
  uploaded_by     TEXT NOT NULL,                        -- organizer_id
  uploaded_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),

  filename        TEXT NOT NULL,
  mime_type       TEXT NOT NULL,
  size_bytes      BIGINT NOT NULL,
  storage_url     TEXT NOT NULL,                        -- S3 / Supabase storage path

  -- Linkage
  associated_with_request_id TEXT REFERENCES info_requests(request_id),
  associated_item_type info_request_item_type,

  -- Engine-extracted content (set by validator)
  extracted_summary TEXT,
  extracted_at    TIMESTAMPTZ,

  -- Lifecycle
  status          document_status NOT NULL DEFAULT 'uploaded',
  status_reason   TEXT,
  replacement_for UUID REFERENCES documents(id),        -- if this replaces an earlier doc

  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_documents_campaign ON documents(campaign_id);
CREATE INDEX idx_documents_request ON documents(associated_with_request_id);
CREATE INDEX idx_documents_status ON documents(status);


-- ─── Decisions / state log ──────────────────────────────────

CREATE TABLE decisions (
  id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  campaign_id     TEXT NOT NULL REFERENCES campaigns(campaign_id) ON DELETE CASCADE,
  decided_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  executor        TEXT NOT NULL,                        -- 'engine' or operator_id
  action          routing_action NOT NULL,
  previous_state  campaign_state NOT NULL,
  new_state       campaign_state NOT NULL,
  reasoning       TEXT NOT NULL,
  override_engine_recommendation BOOLEAN NOT NULL DEFAULT FALSE,
  engine_recommended_action routing_action,

  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_decisions_campaign ON decisions(campaign_id);
CREATE INDEX idx_decisions_executor ON decisions(executor);
CREATE INDEX idx_decisions_decided_at ON decisions(decided_at);
CREATE INDEX idx_decisions_override ON decisions(override_engine_recommendation) WHERE override_engine_recommendation = TRUE;


-- ─── Reassignment events ────────────────────────────────────

CREATE TABLE reassignment_events (
  id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  campaign_id     TEXT NOT NULL REFERENCES campaigns(campaign_id) ON DELETE CASCADE,
  ts              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  operator_id     TEXT NOT NULL,
  from_team       assigned_team NOT NULL,
  to_team         assigned_team NOT NULL,
  reason          TEXT NOT NULL,

  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_reassignment_campaign ON reassignment_events(campaign_id);


-- ─── Charity registry ───────────────────────────────────────

CREATE TABLE charity_registry (
  id              TEXT PRIMARY KEY,                     -- e.g., PARTNER_PCRF
  name            TEXT NOT NULL,
  registry        TEXT NOT NULL,
  registration_number TEXT NOT NULL,
  verified        BOOLEAN NOT NULL DEFAULT TRUE,
  regions_of_operation TEXT[] NOT NULL DEFAULT '{}',
  corridor_pre_approvals TEXT[] NOT NULL DEFAULT '{}',
  trust_rating    TEXT,

  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_charity_regions ON charity_registry USING GIN (regions_of_operation);


-- ─── Sanctions regions ──────────────────────────────────────

CREATE TABLE sanctions_regions (
  iso             CHAR(2) PRIMARY KEY,
  name            TEXT NOT NULL,
  program         TEXT NOT NULL,
  risk_level      TEXT NOT NULL,                        -- 'medium' | 'high' | 'blocked_for_most'
  partner_corridor_required BOOLEAN NOT NULL DEFAULT TRUE,
  notes           TEXT,

  updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- ─── Jurisprudence corpus (vector search) ───────────────────

CREATE TABLE jurisprudence_chunks (
  id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  source_id       TEXT NOT NULL,                        -- e.g., 'lg-zakat-policy-2025-02-24'
  source_title    TEXT NOT NULL,
  source_url      TEXT,
  section         TEXT,
  tier            INT NOT NULL,                         -- 1-5 per corpus doc

  -- Metadata for filtered retrieval
  madhhab         TEXT,                                  -- 'hanafi' | 'maliki' | 'shafii' | 'hanbali' | 'contemporary' | null
  topic           TEXT,
  authority_level TEXT,
  applies_to_categories TEXT[],                         -- LG donor toggles

  -- Content + embedding
  content         TEXT NOT NULL,
  embedding       vector(1024) NOT NULL,                -- voyage-3 or text-embedding-3-large

  -- Source tracking
  published_at    DATE,
  ingested_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  
  UNIQUE (source_id, section)
);

-- ivfflat index deferred for prototype per CLAUDE.md gotcha #2 (corpus is
-- ~30 chunks; brute-force cosine is faster until 200+ rows).
-- CREATE INDEX idx_jurisprudence_embedding ON jurisprudence_chunks
--   USING ivfflat (embedding vector_cosine_ops)
--   WITH (lists = 100);
CREATE INDEX idx_jurisprudence_madhhab ON jurisprudence_chunks(madhhab);
CREATE INDEX idx_jurisprudence_tier ON jurisprudence_chunks(tier);
CREATE INDEX idx_jurisprudence_categories ON jurisprudence_chunks USING GIN (applies_to_categories);


-- ─── Campaign embeddings (cluster detection) ────────────────

CREATE TABLE campaign_embeddings (
  campaign_id     TEXT PRIMARY KEY REFERENCES campaigns(campaign_id) ON DELETE CASCADE,
  embedding       vector(1024) NOT NULL,
  embedded_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ivfflat index deferred for prototype per CLAUDE.md gotcha #2.
-- CREATE INDEX idx_campaign_embeddings ON campaign_embeddings
--   USING ivfflat (embedding vector_cosine_ops)
--   WITH (lists = 100);


-- ─── Auto-decision audit feed ───────────────────────────────

CREATE TABLE auto_decision_audit (
  id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  campaign_id     TEXT NOT NULL REFERENCES campaigns(campaign_id),
  action          routing_action NOT NULL,
  executed_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  executor        TEXT NOT NULL DEFAULT 'engine',
  reasoning       TEXT NOT NULL,

  -- Sampling for spot-check
  sampled_for_review BOOLEAN NOT NULL DEFAULT FALSE,
  sampled_at      TIMESTAMPTZ,
  reviewer_id     TEXT,
  reviewer_concurred BOOLEAN,
  reviewer_note   TEXT,
  reviewed_at     TIMESTAMPTZ,

  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_audit_executed_at ON auto_decision_audit(executed_at);
CREATE INDEX idx_audit_sampled ON auto_decision_audit(sampled_for_review)
  WHERE sampled_for_review = TRUE;


-- ─── Eval set (for prompt iteration tracking) ──────────────

CREATE TABLE eval_runs (
  id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  ran_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  engine_version  TEXT NOT NULL,
  prompt_version  TEXT NOT NULL,
  case_id         TEXT NOT NULL,                        -- e.g., 'C008'
  hard_correctness_passed INT NOT NULL,
  hard_correctness_total INT NOT NULL,
  soft_correctness_score NUMERIC(3, 2),
  full_output     JSONB NOT NULL,
  cost_usd        NUMERIC(6, 4),
  latency_seconds NUMERIC(6, 2),

  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_eval_runs_case ON eval_runs(case_id);
CREATE INDEX idx_eval_runs_ran_at ON eval_runs(ran_at);


-- ─── Triggers for updated_at ───────────────────────────────

CREATE OR REPLACE FUNCTION set_updated_at() RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = NOW();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER organizers_updated_at BEFORE UPDATE ON organizers
  FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER campaigns_updated_at BEFORE UPDATE ON campaigns
  FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER intelligence_records_updated_at BEFORE UPDATE ON intelligence_records
  FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER documents_updated_at BEFORE UPDATE ON documents
  FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER charity_registry_updated_at BEFORE UPDATE ON charity_registry
  FOR EACH ROW EXECUTE FUNCTION set_updated_at();
