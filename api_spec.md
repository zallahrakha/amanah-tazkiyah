# Amanah Tazkiyah — API Specification

FastAPI endpoint specification. All request/response shapes
correspond to Pydantic models in `schema.py`. Auth is disabled for
the demo; in production every operator endpoint requires
authenticated session, every organizer endpoint requires campaign
ownership.

Base URL: `https://api.amanahtazkiyah.com/v1` (production)
Local dev: `http://localhost:8000/v1`

## Conventions

- All timestamps are ISO 8601 UTC.
- All monetary amounts are decimal strings ("250000.00").
- Errors follow RFC 7807 problem details:
  ```json
  {
    "type": "https://amanahtazkiyah.com/errors/validation",
    "title": "Validation error",
    "status": 422,
    "detail": "story.amount_breakdown is required for personal fundraisers",
    "instance": "/campaigns",
    "errors": [{"field": "story.amount_breakdown", "code": "required"}]
  }
  ```
- Pagination: `?limit=20&cursor=<opaque>` returns
  `{"items": [...], "next_cursor": "..."}`.

---

## Campaigns

### `POST /campaigns`
Create a campaign from organizer intake. Triggers engine Phase 1
synchronously (returns when the intelligence record is ready, typically
2-5 seconds). Auto-executable campaigns may have already acted by the
time this returns.

**Body:** `CampaignIntake` (the schema model)

**Response 201:**
```json
{
  "campaign": {...CampaignIntake},
  "intelligence_record": {...CampaignIntelligenceRecord},
  "auto_action_taken": "auto_info_request_sent" | null,
  "estimated_review_time_minutes": 4.0
}
```

**Errors:** 422 on invalid intake, 500 if engine fails (campaign saved,
record set to `engine_analyzing` for retry).

---

### `GET /campaigns/{campaign_id}`
Retrieve campaign + full intelligence record.

**Response 200:**
```json
{
  "campaign": {...CampaignIntake},
  "intelligence_record": {...CampaignIntelligenceRecord},
  "documents": [{...Document}],
  "info_requests": [{...PendingInfoRequest}],
  "info_responses": [{...InfoResponse}],
  "decisions": [{...DecisionLog}]
}
```

---

### `GET /campaigns`
List campaigns with filters. Used by the operator queue.

**Query params:**
- `state`: comma-separated list of `CampaignState` values
- `assigned_team`: filter by routing.assigned_team
- `priority`: comma-separated `low,medium,high,urgent`
- `cluster_id`: filter by cluster membership
- `submitted_after` / `submitted_before`: ISO timestamps
- `q`: text search across title, tagline, story
- `limit` (default 20, max 100), `cursor`

**Response 200:**
```json
{
  "items": [
    {
      "campaign_id": "C008",
      "title": "Help my family survive in Gaza",
      "state": "awaiting_operator_decision",
      "routing": {...short summary},
      "submitted_at": "...",
      "elapsed_minutes": 40
    }
  ],
  "next_cursor": "...",
  "total_count": 47
}
```

---

### `POST /campaigns/{campaign_id}/approve`
Operator approves the campaign. Transitions to `approved`.

**Body:**
```json
{
  "operator_id": "a.nabilah",
  "note": "string, optional",
  "override_engine_recommendation": false
}
```

**Response 200:** Updated `CampaignIntelligenceRecord`

---

### `POST /campaigns/{campaign_id}/reject`
Operator rejects the campaign.

**Body:**
```json
{
  "operator_id": "a.nabilah",
  "reason": "string, required",
  "appeal_path_offered": true,
  "override_engine_recommendation": false
}
```

**Response 200:** Updated record.

---

### `POST /campaigns/{campaign_id}/reassign-lane`
Move a campaign to a different review team. Replaces the old
"override engine" affordance with a structured event.

**Body:**
```json
{
  "operator_id": "a.nabilah",
  "to_team": "zakat_experts_team",
  "reason": "Mixed eligibility needs zakat scholar review beyond template wording"
}
```

**Response 200:**
```json
{
  "intelligence_record": {...updated},
  "reassignment_event": {...ReassignmentEvent}
}
```

---

## Info Requests

### `POST /campaigns/{campaign_id}/info-requests/draft`
Manually trigger the info request drafter. Typically called internally
by the engine, but exposed for cases where the operator wants to
generate an info request that the engine didn't propose.

**Body:**
```json
{
  "operator_id": "a.nabilah",
  "gaps": ["beneficiary_country", "fund_distribution_breakdown"],
  "rationale": "Reviewer judgment: need more specifics before approval"
}
```

**Response 201:** `PendingInfoRequest` (auto_send_eligible will be
false; this is a manual draft).

---

### `POST /campaigns/{campaign_id}/info-requests/{request_id}/send`
Operator sends a drafted info request. Skipped for auto-sent
requests (which dispatch automatically on creation).

**Body:**
```json
{
  "operator_id": "a.nabilah",
  "edited_message": "string, optional — if reviewer edited the draft"
}
```

**Response 200:**
```json
{
  "info_request": {...updated with sent_at, sent_by},
  "campaign_state": "awaiting_organizer_info_human_sent"
}
```

---

### `POST /campaigns/{campaign_id}/info-requests/{request_id}/recall`
Recall an auto-sent info request within the 30-minute window. The
organizer's email link goes dead.

**Body:**
```json
{
  "operator_id": "a.nabilah",
  "reason": "string, required"
}
```

**Response 200:** Updated request with `recalled_at` populated.

**Errors:** 409 if outside recall window.

---

### `POST /campaigns/{campaign_id}/info-requests/{request_id}/respond`
Organizer submits a response. Synchronously runs the info response
validator and updates the intelligence record.

**Body:**
```json
{
  "organizer_message": "string, optional",
  "received_items": [
    {
      "item_type": "charity_partner_attestation",
      "text_content": "string, if text response",
      "document_id": "uuid, if document upload"
    }
  ]
}
```

**Response 200:**
```json
{
  "info_response": {...InfoResponse with validation},
  "campaign_state": "awaiting_operator_decision",
  "trust_score_delta": {"before": 0.45, "after": 0.78},
  "follow_up_request": {...PendingInfoRequest} | null
}
```

---

## Documents

### `POST /campaigns/{campaign_id}/documents`
Upload a document. Multipart form upload.

**Form fields:**
- `file`: binary
- `item_type`: optional, links to specific InfoRequestItem
- `associated_with_request_id`: optional

**Response 201:**
```json
{
  "document": {...Document},
  "extracted_summary": "string, set by engine after extraction"
}
```

---

### `GET /campaigns/{campaign_id}/documents`
List all documents for a campaign.

**Response 200:** `{"items": [{...Document}]}`

---

### `GET /documents/{document_id}`
Download document. Returns the file bytes with appropriate
content-type header. Mocked in the demo.

---

### `POST /documents/{document_id}/request-replacement`
Operator marks a document as needing replacement. Generates a focused
info request for the organizer.

**Body:**
```json
{
  "operator_id": "a.nabilah",
  "reason": "Letter is undated; please provide a dated version on PCRF letterhead"
}
```

**Response 200:**
```json
{
  "document": {...updated status=replacement_requested},
  "info_request": {...new PendingInfoRequest with one item}
}
```

---

## Clusters

### `GET /clusters`
List active crisis clusters.

**Response 200:**
```json
{
  "items": [
    {
      "cluster_id": "gaza_emergency_relief_2026_05",
      "cluster_theme": "Gaza emergency relief - May 2026",
      "campaign_count": 28,
      "verified_partner_count": 4,
      "consolidation_candidate_count": 4,
      "likely_duplicate_count": 2,
      "awaiting_organizer_info_count": 4,
      "total_goal_usd": 1200000,
      "first_campaign_at": "2026-05-08T...",
      "last_campaign_at": "2026-05-21T..."
    }
  ]
}
```

---

### `GET /clusters/{cluster_id}`
Detailed cluster view with categorized campaigns.

**Response 200:**
```json
{
  "cluster": {...meta},
  "verified_partner_campaigns": [{...campaign summary}],
  "consolidation_candidates": [{...with merge_suggestion}],
  "likely_duplicates": [{...pair: [a, b], similarity}],
  "awaiting_organizer_info": [{...with draft_partner_suggestion}],
  "independent_campaigns": [{...summary}]
}
```

---

### `POST /clusters/{cluster_id}/batch-action`
Batch operator action — e.g., send all 4 partner-suggestion drafts
at once.

**Body:**
```json
{
  "operator_id": "a.nabilah",
  "action": "send_partner_suggestions" | "request_consolidation" | "flag_duplicates",
  "target_campaign_ids": ["C008", "C028", "C033", "C039"]
}
```

**Response 200:** Per-campaign result with sent/failed indicator.

---

## Queue

### `GET /queue`
Operator's actionable queue. Excludes states that don't need
human attention (auto-executed, awaiting organizer, etc.).

**Query params:** Same as `GET /campaigns` plus
- `lane`: restrict to a specific assigned_team
- `operator_id`: show only items assigned to a specific operator

**Response 200:**
```json
{
  "urgent": [{...campaign summary}],
  "high": [{...}],
  "medium": [{...}],
  "low": [{...}],
  "crisis_clusters_active": [{...cluster meta}],
  "stats": {
    "total_actionable": 23,
    "your_assigned": 7,
    "auto_executed_today": 142,
    "auto_executed_pending_spot_check": 14
  }
}
```

---

## Auto-decisions audit

### `GET /auto-decisions`
Feed of recent auto-executed engine actions for spot-check sampling.

**Query params:**
- `action`: `auto_approved` | `auto_rejected` | `auto_info_request_sent`
- `sampled_only`: boolean — show only items already flagged for review
- `from` / `to`: time range
- `limit`, `cursor`

**Response 200:**
```json
{
  "items": [
    {
      "audit_id": "...",
      "campaign_id": "C006",
      "action": "auto_approved",
      "executed_at": "...",
      "reasoning": "All auto-approve conditions met: high trust org, ...",
      "sampled_for_review": false,
      "reviewer_concurred": null
    }
  ]
}
```

---

### `POST /auto-decisions/{audit_id}/flag-for-review`
Pull a previously auto-executed campaign back for human review.

**Body:**
```json
{
  "operator_id": "a.nabilah",
  "reason": "Random spot-check"
}
```

**Response 200:** Marks for review. Campaign state may revert to a
review state if the operator decides to reverse the engine's action.

---

### `POST /auto-decisions/{audit_id}/review`
Record a reviewer's spot-check verdict.

**Body:**
```json
{
  "reviewer_id": "a.nabilah",
  "concurred": true,
  "note": "Looked at the campaign; engine call was correct."
}
```

**Response 200:** Updated audit record.

---

## Engine (introspection / dev)

### `POST /engine/process`
Run the full engine pipeline on a campaign intake. Used internally;
exposed for testing.

**Body:** `CampaignIntake`

**Response 200:** `CampaignIntelligenceRecord` (without persisting).

---

### `POST /engine/validate-response`
Run the info response validator on a request + response pair.

**Body:**
```json
{
  "request": {...PendingInfoRequest},
  "response": {
    "organizer_message": "...",
    "items_received": [...]
  }
}
```

**Response 200:** `InfoResponse`

---

## Search & retrieval (internal)

### `POST /search/similar-campaigns`
Vector similarity search over campaign embeddings. Used by cluster
analyzer.

**Body:**
```json
{
  "campaign_id": "C008",
  "top_k": 10,
  "filter": {"submitted_after": "...", "state_not_in": ["rejected"]}
}
```

**Response 200:**
```json
{
  "results": [
    {"campaign_id": "C006", "similarity": 0.71, "campaign": {...summary}}
  ]
}
```

---

### `POST /search/jurisprudence`
RAG retrieval over jurisprudence corpus with metadata filters.

**Body:**
```json
{
  "query": "zakat eligibility masjid construction",
  "filters": {
    "madhhab": ["hanafi", "shafii"],
    "applies_to_categories": ["community_welfare"],
    "tier_in": [1, 2, 3]
  },
  "top_k": 5,
  "pin_source_ids": ["lg-zakat-policy-2025-02-24"]
}
```

**Response 200:**
```json
{
  "chunks": [
    {
      "source_id": "...",
      "source_title": "...",
      "section": "...",
      "content": "...",
      "similarity": 0.84
    }
  ]
}
```

---

## Health & metadata

### `GET /health`
Basic liveness check.

**Response 200:** `{"status": "ok", "engine_version": "0.3.1"}`

---

### `GET /meta/policy-rules`
Returns the current mechanical-rules allowlist and auto-execution
thresholds. Useful for the frontend to render explanations.

**Response 200:**
```json
{
  "mechanical_info_request_rules": [...frozenset values],
  "auto_execution_thresholds": {...from mock_data.json or env config}
}
```
