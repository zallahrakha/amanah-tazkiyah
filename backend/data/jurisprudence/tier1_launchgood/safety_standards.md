---
source_id: lg-safety-standards
source_title: LaunchGood Trust & Safety Standards
madhhab: none
tier: 1
authority_level: highest
applies_to_categories: [poor_and_needy, community_welfare, new_muslims, religious_support, non_muslims]
source_url: https://www.launchgood.com/safety
published: 2025-02-24
---

> NOTE: reconstructed from policy summary, verify against launchgood.com/safety before production. Live retrieval was unavailable in the build environment; this is a concise, accurate summary of LaunchGood's Trust & Safety framework as understood at design time. Confirm exact wording, regional tiers, and SLA figures against the live page before production use.

## Purpose of the review

Every fundraiser submitted to LaunchGood is reviewed before it can collect funds. The review confirms the organizer's identity, the legitimacy of the cause, the accuracy of the funding goal and use of funds, and the campaign's compliance with sanctions and platform policy. The goal is donor trust: a donor should be confident that their contribution reaches the stated beneficiary.

## Fraud and risk signals

Reviewers (and the engine's trust module) weigh signals including:

- **Identity inconsistencies** — name/document mismatch, unverifiable organizer, newly created accounts with large goals.
- **Beneficiary verification gaps** — no evidence linking the organizer to the stated beneficiary, especially for personal medical or relief fundraisers.
- **Goal-to-narrative mismatch** — funding amount unsupported by the described need, vague or shifting use of funds.
- **Duplicate or templated content** — narratives copied across campaigns, surge duplicates during crises.
- **External reputation signals** — prior chargebacks, complaints, or removed campaigns associated with the organizer.
- **Document quality** — missing, low-quality, or inconsistent supporting documents (medical letters, invoices, registration certificates).

High-severity signals can be cleared by stronger evidence — for example, a verified charity-partner attestation vouching for a personal high-risk fundraiser, or supporting documents that resolve the gap.

## Regional risk tiers

Documentation and review depth scale with regional risk:

- **Tier A — US / Canada / UK / Australia / New Zealand:** standard identity and cause verification; charity-registry checks for organization fundraisers (e.g., IRS 501(c)(3), UK Charity Commission, CRA, ACNC).
- **Tier B — G7 and broader Europe:** standard verification with added attention to cross-border fund flow.
- **Tier C — Rest of world, including high-risk and OFAC-relevant regions:** enhanced due diligence, sanctions screening, and frequently a verified local partner organization as the conduit. Personal fundraisers in conflict zones are routed for partner introduction rather than direct payout where required.

## Sanctions screening

Campaigns connected to sanctioned regions, entities, or individuals are screened against OFAC SDN and country sanctions programs. A confirmed sanctions hit is grounds for auto-rejection. Ambiguous matches are escalated to human review with the longest SLA, never auto-approved.

## Verification documentation

Required documentation varies by campaign type and region: government ID for organizers; medical letters or hospital documentation for medical campaigns; invoices or quotes for project-cost campaigns; charity-registration certificates for organization fundraisers; and a partner attestation where a verified partner vouches for a high-risk personal campaign.

## Review SLAs and routing

Review effort is tiered: straightforward low-risk campaigns clear quickly (roughly 1–6 hours), standard campaigns within 24–48 hours, and sanctions/OFAC-relevant cases take 48+ hours with enhanced screening. The engine plugs into these existing lanes: it acts autonomously only on mechanically determinable cases (verified-partner auto-approve, sanctions-hit auto-reject, mechanical info requests) and routes everything requiring judgment to the human queue.
