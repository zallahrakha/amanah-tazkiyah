# Amanah Tazkiyah — Jurisprudence & Policy Corpus

Shortlist of 25 sources to ingest into the vector store for the
prototype demo. Organized in five tiers from operational (LG's own
policy, which is the source of truth) to scholarly (classical madhhab
references) to compliance (external signal sources).

## Operating principles

1. **LaunchGood's published policy is the source of truth.** When the
   engine's classical-fiqh retrieval and LaunchGood's policy disagree,
   the engine defers to LG policy and surfaces the disagreement to
   the reviewer rather than overriding silently.

2. **Curate aggressively, don't bulk-ingest.** A focused 25-document
   corpus outperforms a 500-document dump for prompt-based reasoning.
   Quality of citation > quantity of context.

3. **Tag every document with metadata.** Frontmatter on every doc:
   `madhhab`, `topic`, `authority_level`, `source_url`, `published`,
   `applies_to_category` (LG donor toggle), `tier`. Retrieval should
   filter on metadata first, then semantic search within the filter.

4. **Maintain the corpus in Obsidian.** One file per source, markdown
   with frontmatter, git-versioned. A sync script (run on commit)
   re-chunks and re-embeds into the vector store. This gives a human-
   editable source of truth without coupling the production system to
   a desktop app.

5. **Public-domain or open-license only for ingestion.** Don't ingest
   copyrighted books verbatim. Use scholarly translations clearly
   marked as public domain or fair-use summaries of contested
   positions written in your own words with citations.

---

## Tier 1 — LaunchGood operational policy (the source of truth)

These docs are what the engine's decisions must align with. If the
engine and a classical text disagree, but LaunchGood's policy is
clear, the engine defers to LaunchGood policy.

1. **LaunchGood Zakat Policy** — `launchgood.com/zakatpolicy`
   - Authority: highest (defines the actual verification rules)
   - Use for: zakat category eligibility, donor-toggle mapping,
     exclusion reasons, mixed-eligibility template wording
   - Ingestion: chunk by section heading

2. **LaunchGood Trust & Safety Standards** — `launchgood.com/safety`
   - Authority: highest (defines the T&S review framework)
   - Use for: compliance rules, fraud signals, regional risk tiers

3. **LaunchGood Campaign Guidelines** — `launchgood.com/guideline`
   - Authority: highest (defines successful campaign components)
   - Use for: content quality scoring, completeness checks

4. **LaunchGood Terms of Use & Payment Policy**
   - `launchgood.com/terms-of-use`
   - Use for: structural constraints, what LG does/doesn't review

5. **Campaign Verification Requirements (Support Center)**
   - `support.launchgood.com/.../campaign-verification-requirements`
   - Use for: documentation requirements by country and campaign type

6. **Requirements when creating a campaign (Support Center)**
   - `support.launchgood.com/.../requirements-when-creating-a-campaign`
   - Use for: the regional compliance table (US/Canada/UK/AU/NZ,
     G7+Europe, Rest of World × local cause / high-risk OFAC)

7. **Ads Compliance Requirements (Support Center)**
   - Use for: organization registration requirements, document needs
     for ads-promoted campaigns

8. **Understanding the LaunchGood fundraiser review process**
   - Use for: SLA expectations (1-6 hr, 24-48 hr, 48+ hr OFAC),
     existing routing lanes the engine plugs into

9. **Age Guidelines (Support Center)**
   - Use for: minor consent rules, parental documentation

---

## Tier 2 — Madhhab references (the four schools LG's policy invokes)

LaunchGood's policy explicitly grounds its donor-toggle categories in
the four Sunni madhhabs and names specific scholars who reviewed each
position. The engine should be able to retrieve madhhab-specific
positions for the contested categories.

10. **Hanafi zakat positions** — compiled summary from `al-Hidayah`
    zakat chapters (public domain translation) with focus on the four
    canonical sources of Hanafi zakat fiqh
    - Authority: high
    - Use for: hanafi positions on mu'allafa al-qulub, fi sabilillah,
      gharimin

11. **Maliki zakat positions** — compiled summary from `Mukhtasar
    Khalil` zakat sections (public domain translation)
    - Use for: maliki positions, especially on non-Muslims toggle and
      hearts-to-be-reconciled category

12. **Shafi'i zakat positions** — compiled summary from `Minhaj
    at-Talibin` zakat sections (public domain translation)
    - Use for: shafi'i positions on new Muslims category

13. **Hanbali zakat positions** — compiled summary from `al-Mughni`
    zakat sections (public domain translation)
    - Use for: hanbali positions, both non-Muslim leaders and new
      Muslims under mu'allafa al-qulub

14. **Comparative madhhab summary on the eight zakat categories**
    - Author-written synthesis citing all four schools, modeled on
      Shaykh Omar Baig's compilation (which underpins LG's policy)
    - Use for: quick cross-school comparison on any single category

---

## Tier 3 — Contemporary scholarly bodies

LaunchGood's policy explicitly cites the contemporary view (with
Shaykh Yusuf al-Qaradawi named) for fi sabilillah. Contemporary
fatwa bodies are critical for edge cases the classical texts don't
address (digital fundraising, modern beneficiary verification,
cross-border zakat).

15. **Yusuf al-Qaradawi — Fiqh az-Zakat, contemporary fi sabilillah
    chapters** (key reference for LG's contemporary interpretation)
    - Use for: fi sabilillah contemporary view, community welfare toggle

16. **AMJA (Assembly of Muslim Jurists of America) — Zakat fatwas
    collection** (`amjaonline.org`)
    - Authority: high — North American context, regularly used by
      LaunchGood's likely scholar network
    - Use for: contemporary US-context zakat questions, cross-border
      issues, digital giving

17. **Yaqeen Institute — Zakat research papers**
    - Use for: contemporary scholarly analysis with primary-source
      citations, accessible reasoning for the engine to mirror

18. **SeekersGuidance — Zakat curriculum** (free educational material)
    - Use for: madhhab-aware practical answers, baseline donor
      questions

19. **Zakat Foundation of America — practical guidance documents**
    - Use for: contemporary operational interpretations relevant to
      campaign-style fundraising

---

## Tier 4 — Islamic finance institutional standards

For complex fundraisers (especially anything involving debt, business
loans, or financial instruments — see C005 in the eval set), the
engine should be able to cite institutional Shariah standards.

20. **AAOIFI Shariah Standard No. 35 — Zakah**
    - Authority: institutional gold standard for Islamic finance
    - Use for: zakat computation, complex asset cases, business-zakah
      questions that may arise in organization fundraisers

21. **IFA-OIC (Islamic Fiqh Academy of OIC) — zakat resolutions**
    - Use for: institutional consensus positions, cross-border zakat

22. **AAOIFI Shariah Standard No. 1 — Trading in Currencies**
    (relevant for cross-currency campaigns)
    - Use for: currency-conversion-related questions

---

## Tier 5 — Compliance and external signals (engine inputs, not jurisprudence)

These aren't part of the RAG corpus per se — they're fetched
on-demand by the engine for trust assessments. Listed here because
they're part of the knowledge layer.

23. **OFAC SDN list and Country Sanctions Programs** —
    `home.treasury.gov/policy-issues/financial-sanctions`
    - Used by: TrustAssessment.sanctions_screening
    - Fetched: real-time per campaign in high-risk regions

24. **Charity registry APIs / data**:
    - US: IRS EO Select Check (501(c)(3) verification)
    - UK: Charity Commission register
    - Canada: CRA registered charities
    - Australia: ACNC
    - Used by: TrustAssessment for organization fundraisers and
      partner-charity validation in personal high-risk cases

25. **Reputable partner organization shortlist** (LG-internal
    canonical list, mocked for prototype)
    - Used by: charity_partner_attestation validation,
      suggested partner introduction for personal high-risk fundraisers
    - Prototype mock: ~15 well-known orgs (Islamic Relief, PCRF,
      Helping Hand for Relief and Development, Penny Appeal,
      Zakat Foundation, MSF, etc.)

---

## Practical ingestion plan for the prototype

For the demo, full Tier 1 (operational policy) and a curated subset
of Tier 2-3 (around 8-10 docs combined) is sufficient. Tiers 4-5 can
be mocked.

**Recommended prototype ingestion:**
- All 9 Tier 1 docs (essential — these define the rules)
- 4 docs from Tier 2 (one comparative summary + targeted excerpts for
  contested categories actually exercised by the 12 mock campaigns)
- 3 docs from Tier 3 (Qaradawi excerpt on fi sabilillah, one AMJA
  fatwa on zakat-eligibility-for-Muslim-only requirement, one
  Yaqeen paper on contemporary zakat)
- Tier 4: cite by reference in prompts, don't ingest full standards
- Tier 5: mock as small JSON files (sanctioned regions list, partner
  shortlist, mock charity registry responses)

**Total prototype corpus: ~16 documents, well-tagged, ~50K tokens
total embedded.**

## Chunking & retrieval strategy

- Chunk by section heading, not fixed token count — preserves
  semantic structure of fiqh texts
- Embed with `text-embedding-3-large` or equivalent
- Store in pgvector or LanceDB with metadata columns: madhhab, topic,
  authority_level, applies_to_category
- Retrieval: filter on metadata first (e.g., "applies_to_category =
  community_welfare AND madhhab IN (hanafi, contemporary)"), then
  semantic search within the filtered subset
- Top-k = 5 typically, with the LG Zakat Policy section pinned as
  always-included for any zakat-related query
- Cite source_id + section in every Citation emitted by the engine

## A note on responsibility

The engine cites and suggests, it does not pronounce fatwa. Every
zakat-verification output carries an explicit affordance for the
human zakat expert to review, modify, or override. LaunchGood's
existing Zakat Team remains the authoritative human in the loop;
Amanah Tazkiyah compresses the time-to-decision and surfaces the
relevant reasoning, never replacing the religious authority that
already exists in their process.
