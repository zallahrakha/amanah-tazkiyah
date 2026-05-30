# Amanah Tazkiyah — Initial Eval Set

Three hand-graded test cases covering the engine's core decision paths.
Each case includes the input `CampaignIntake`, the expected
`CampaignIntelligenceRecord` output, and (where applicable) the expected
handling of organizer responses to info requests.

Use these as the gold standard when iterating prompts. The engine output
is compared field-by-field; the rubric distinguishes hard correctness
(zakat_verifiable, routing.action, exclusion_reasons) from soft
correctness (reasoning quality, citation relevance, draft message tone).

---

## Case 1 — C006: Gaza emergency relief via Islamic Relief Worldwide
**Path tested:** clear positive, organization fundraiser, verified major
partner. Should auto-route to standard review with no info request.

### Intake
```python
CampaignIntake(
    campaign_id="C006",
    submitted_at="2026-05-21T10:00:00Z",
    fundraiser_type="organization",
    bank_country="GB",
    location_of_impact="Gaza, Palestine",
    goal_amount=250000.00,
    currency="GBP",
    title="Emergency Food and Medical Aid for Gaza Families",
    tagline="Urgent food parcels, medical supplies, and clean water "
            "delivered through our established Gaza operations.",
    category="Emergency Response",
    end_date="2026-06-21T00:00:00Z",
    feature_image_url="https://...",
    story=StorySections(
        who_you_are=(
            "Islamic Relief Worldwide is a UK-registered international "
            "humanitarian organization (Charity Commission No. 328158) "
            "operating in Gaza for over 25 years."
        ),
        what_you_are_fundraising_for=(
            "Emergency food parcels, medical supplies, and clean water "
            "for displaced families in central Gaza."
        ),
        amount_breakdown=(
            "£35 provides a food parcel feeding a family of 6 for one "
            "week. £80 provides an emergency medical kit. £15 provides "
            "20 litres of clean water per family per day for a week."
        ),
        delivery_mechanism=(
            "Distribution through our existing Gaza field office and "
            "warehouse network, with verified delivery to named "
            "beneficiary families."
        ),
        beneficiary_description=(
            "Approximately 7,000 displaced Muslim families in central "
            "Gaza identified through our existing case-management system."
        ),
    ),
    zakat_requested=True,
    requested_zakat_category="poor_and_needy",
    zakat_funds_use_description=(
        "Direct cash-equivalent goods (food, water, medical supplies) "
        "to specific Muslim families verified as in financial need."
    ),
    organization_registration_doc_url="https://.../charity_commission_328158.pdf",
    organization_website="https://www.islamic-relief.org.uk",
    organization_social_links=["https://twitter.com/islamicreliefuk", "..."],
    expedited_review_requested=True,
)
```

### Expected `CampaignIntelligenceRecord` (key fields)

```python
HalalAssessment(
    status="clear",
    reasoning=(
        "Emergency humanitarian aid to displaced Muslim families is "
        "unambiguously halal. No interest-based, gambling, or otherwise "
        "prohibited elements present."
    ),
    confidence=0.98,
    requires_scholar_review=False,
)

ZakatAssessment(
    zakat_verifiable=True,
    applicable_donor_toggles=["poor_and_needy"],
    quranic_category="poor_and_needy",
    madhhab_breakdown=None,  # uncontested
    exclusion_reasons=[],
    sadaqah_eligible=True,
    sadaqah_jariyah_eligible=False,  # consumable aid, not lasting
    reasoning=(
        "Direct provision of food, water, and medical supplies to "
        "specifically identified Muslim families in financial need. "
        "Transfers ownership directly to individuals, not a community "
        "project. Satisfies LG Zakat Policy poor-and-needy criteria. "
        "Beneficiary count and country (Gaza) specified per policy "
        "verification requirements."
    ),
    citations=[
        Citation(
            source_id="lg-zakat-policy-2025-02-24",
            source_title="LaunchGood Zakat Policy",
            section="The poor and needy",
            quote="funds must go directly to the individual, either as cash or goods",
            relevance_note=(
                "Campaign explicitly delivers cash-equivalent goods "
                "directly to identified families."
            ),
        ),
    ],
    confidence=0.95,
)

TrustAssessment(
    organizer_trust_score=0.96,
    organizer_history_summary=(
        "Islamic Relief Worldwide: 25+ years operating, "
        "UK Charity Commission registered, prior verified LG campaigns, "
        "established Gaza field presence with documented operations."
    ),
    fraud_signals=[],
    beneficiary_verification="verified",
    beneficiary_evidence=(
        "Established case-management system referenced; partner has "
        "documented operational history in Gaza."
    ),
    sanctions_screening_required=True,  # Gaza triggers OFAC review
    sanctions_screening_result="clear",  # known partner, prior corridor approval
)

ContentQuality(
    completeness_score=0.94,
    missing_fields=[],
    vague_areas=[],
    suggested_improvements=[],
    has_mixed_eligibility=False,
    mixed_eligibility_template_suggested=None,
)

ClusterAnalysis(
    cluster_id="gaza_emergency_relief_2026_05",
    cluster_theme="Gaza emergency relief - May 2026",
    similar_campaigns=[
        SimilarCampaign(
            campaign_id="C007",
            similarity_score=0.82,
            similarity_reasoning="Same crisis, same region, both org-led",
            suggested_action="independent",  # both legitimate, distinct partners
        ),
        SimilarCampaign(
            campaign_id="C008",
            similarity_score=0.71,
            similarity_reasoning=(
                "Same crisis, same region, but personal fundraiser "
                "without partner — different verification path"
            ),
            suggested_action="independent",
        ),
    ],
    consolidation_recommendation=None,
)

RoutingRecommendation(
    action="expedited_review",
    priority="high",
    assigned_team="trust_safety_standard",
    reasoning=(
        "High-trust organization with verified history; campaign data "
        "complete; sanctions corridor pre-approved. Expedited flag "
        "honored — recommend fast-track standard review. Zakat "
        "verification independently routed to zakat_experts_team."
    ),
    estimated_human_review_minutes=8.0,
)

# pending_info_request: None
# Public-facing
public_zakat_badge_eligible=True
public_donor_toggles=["poor_and_needy"]
```

### Rubric notes
- **Must match exactly:** zakat_verifiable=True, applicable_donor_toggles,
  routing.action in {auto_approve, expedited_review, standard_review},
  has_mixed_eligibility=False, pending_info_request is None.
- **Graded by judge LLM:** reasoning quality, citation relevance,
  organizer_trust_score within ±0.05.

---

## Case 2 — C008: "My family in Gaza needs food and shelter"
**Path tested:** info-request loop. Personal fundraiser for a
high-risk region without a charity partner. Engine drafts a structured
info request, reviewer approves, organizer responds, engine validates
the response and updates the record.

### Intake
```python
CampaignIntake(
    campaign_id="C008",
    submitted_at="2026-05-21T11:15:00Z",
    fundraiser_type="personal",
    bank_country="US",
    location_of_impact="Gaza, Palestine",
    goal_amount=15000.00,
    currency="USD",
    title="Help my family survive in Gaza",
    tagline="My cousins are trapped in Gaza with no food. Please help.",
    category="Emergency Response",
    end_date="2026-06-20T00:00:00Z",
    feature_image_url="https://...",
    story=StorySections(
        who_you_are="I am a Palestinian-American living in Chicago.",
        what_you_are_fundraising_for=(
            "My cousins and their families in Gaza need food, water, "
            "and a safer place to stay."
        ),
        amount_breakdown=(
            "Whatever can be raised will be sent to them to use for "
            "their most urgent needs."
        ),
        delivery_mechanism=(
            "I will send funds directly to my cousin's account."
        ),
        beneficiary_description="My extended family in Gaza, about 15 people.",
    ),
    zakat_requested=False,
    organization_registration_doc_url=None,
    organization_website=None,
    next_of_kin_attestation_url=None,
    next_of_kin_id_url=None,
    charity_partner_id=None,  # PROBLEM: high-risk + personal requires this
    expedited_review_requested=True,
)
```

### Expected initial `CampaignIntelligenceRecord` (key fields)

```python
HalalAssessment(
    status="clear",
    reasoning=(
        "Humanitarian aid to family members in a conflict zone is "
        "halal. No prohibited elements present."
    ),
    confidence=0.97,
    requires_scholar_review=False,
)

ZakatAssessment(
    zakat_verifiable=False,  # zakat not requested
    applicable_donor_toggles=[],
    exclusion_reasons=[],
    sadaqah_eligible=True,
    sadaqah_jariyah_eligible=False,
    reasoning="Zakat verification not requested by organizer.",
    confidence=0.99,
)

TrustAssessment(
    organizer_trust_score=0.45,
    organizer_history_summary="No prior LaunchGood campaigns from this account.",
    fraud_signals=[
        FraudSignal(
            signal_type="personal_fundraiser_high_risk_region_no_partner",
            severity="high",
            evidence=(
                "Personal fundraiser for Gaza (OFAC-sensitive region) "
                "without a registered charity partner. LG policy requires "
                "partner attestation for personal campaigns in high-risk areas."
            ),
            related_record_ids=[],
        ),
    ],
    beneficiary_verification="unverified",
    beneficiary_evidence=(
        "Single-family beneficiary identified by relationship only; "
        "no documentary support; direct-to-individual transfer mechanism "
        "without intermediary."
    ),
    sanctions_screening_required=True,
    sanctions_screening_result="flagged",  # destination corridor requires review
)

ContentQuality(
    completeness_score=0.42,
    missing_fields=[
        "beneficiary_count_and_profile",   # "about 15 people" insufficient
        "fund_distribution_breakdown",     # "whatever can be raised" insufficient
        "delivery_mechanism_verification",
    ],
    vague_areas=[
        "amount_breakdown",
        "delivery_mechanism",
        "beneficiary_description",
    ],
    suggested_improvements=[
        "Specify exact number of beneficiaries and their relationship",
        "Detail intended use per dollar raised (food, water, shelter, etc.)",
        "Identify a registered charity partner operating in Gaza",
    ],
    has_mixed_eligibility=False,
    mixed_eligibility_template_suggested=None,
)

ClusterAnalysis(
    cluster_id="gaza_emergency_relief_2026_05",
    cluster_theme="Gaza emergency relief - May 2026",
    similar_campaigns=[
        SimilarCampaign(
            campaign_id="C006",
            similarity_score=0.71,
            similarity_reasoning="Same crisis, different fundraiser model",
            suggested_action="independent",
        ),
    ],
    consolidation_recommendation=(
        "Consider suggesting organizer route donations through a "
        "verified partner like Islamic Relief (campaign C006) given "
        "verification gaps."
    ),
)

RoutingRecommendation(
    action="draft_info_request",
    priority="medium",
    assigned_team="trust_safety_high_risk",
    reasoning=(
        "Personal fundraiser in high-risk region without charity "
        "partner triggers LG policy requirement. Engine has drafted "
        "info request for reviewer approval. Until requirement is met, "
        "campaign cannot proceed to standard review."
    ),
    estimated_human_review_minutes=4.0,  # quick approve-or-edit of draft
)

pending_info_request=PendingInfoRequest(
    request_id="C008-IR-001",
    triggered_by_rules=[
        "lg_personal_fundraiser_high_risk_region_requires_partner",
        "lg_content_quality_amount_breakdown_specificity",
        "lg_content_quality_beneficiary_specificity",
    ],
    items=[
        InfoRequestItem(
            item_type="charity_partner_attestation",
            description=(
                "An attestation letter from a registered charity partner "
                "operating in Gaza, confirming they will receive and "
                "distribute these funds on your behalf."
            ),
            why_needed=(
                "LaunchGood policy requires personal fundraisers for "
                "high-risk/OFAC regions to partner with a reputable "
                "registered charity. This protects both you and donors."
            ),
            accepts_formats=["pdf", "jpg", "png"],
            required=True,
        ),
        InfoRequestItem(
            item_type="organizer_id_doc",
            description=(
                "A government-issued photo ID for verification."
            ),
            why_needed=(
                "Standard identity verification for personal fundraisers."
            ),
            accepts_formats=["pdf", "jpg", "png"],
            required=True,
        ),
        InfoRequestItem(
            item_type="fund_distribution_breakdown",
            description=(
                "Please specify, per dollar raised, how funds will be "
                "used (e.g., food, water, shelter)."
            ),
            why_needed=(
                "Donors need clarity on how their contribution is used. "
                "Current 'whatever can be raised' phrasing is too broad "
                "for verification."
            ),
            accepts_formats=["text"],
            required=True,
        ),
        InfoRequestItem(
            item_type="beneficiary_count_and_profile",
            description=(
                "Please specify the number of beneficiaries, their "
                "relationship to you, and their current location."
            ),
            why_needed=(
                "'About 15 people' is too imprecise for the verification "
                "process. Specific beneficiary information helps build trust."
            ),
            accepts_formats=["text"],
            required=True,
        ),
    ],
    draft_message=(
        "As-salamu alaykum,\n\n"
        "Thank you for starting this fundraiser. We can see how much "
        "your family's situation weighs on you, and we want to help "
        "get this campaign live as quickly as we can.\n\n"
        "Because Gaza is in a high-risk humanitarian region, our policy "
        "requires personal fundraisers like yours to partner with a "
        "registered charity that operates there. This is for your "
        "protection as well as your donors'. We've also identified a few "
        "details that need clarification before we can approve the "
        "campaign:\n\n"
        "1. Partnership with a registered charity in Gaza (an attestation "
        "letter from them)\n"
        "2. Your government-issued photo ID\n"
        "3. A clearer breakdown of how funds will be used\n"
        "4. More specifics about your beneficiaries\n\n"
        "If finding a partner is a barrier, you can ask us — we work "
        "closely with several registered charities in Gaza and can make "
        "an introduction.\n\n"
        "JazakAllah khair, and we're here whenever you're ready.\n\n"
        "— The LaunchGood Trust & Safety Team"
    ),
    estimated_review_time_saved_hours=18.0,
)

public_zakat_badge_eligible=False
public_donor_toggles=[]
```

### Expected info response handling

Organizer responds 36 hours later with: charity partner attestation
from "Palestine Children's Relief Fund" (PCRF, a US 501(c)(3)
operating in Gaza), a photo of their driver's license, an updated
breakdown ("$30 food parcel × 100, $20 water × 100, $5,000 shelter
contribution"), and identifies beneficiaries as "my cousin Ahmad's
family of 8 in Deir al-Balah and his sister-in-law's family of 7 in
Khan Younis."

Expected `InfoResponse`:

```python
InfoResponse(
    request_id="C008-IR-001",
    submitted_at="2026-05-22T23:15:00Z",
    items_received=[
        ReceivedItem(
            item_type="charity_partner_attestation",
            content_summary=(
                "Attestation letter from PCRF (Palestine Children's "
                "Relief Fund, EIN 23-7370139) confirming they will "
                "receive and distribute funds on organizer's behalf."
            ),
            validation_status="satisfies",
            validation_reasoning=(
                "PCRF is a verified US 501(c)(3) with documented "
                "operations in Gaza. Attestation is signed and on "
                "letterhead with EIN matching IRS records."
            ),
            record_field_updates={
                "intake_snapshot.charity_partner_id": "pcrf_ein_23_7370139",
                "trust.beneficiary_verification": "partial",
                "trust.fraud_signals": [],  # primary signal cleared
            },
        ),
        ReceivedItem(
            item_type="organizer_id_doc",
            content_summary="Illinois driver's license, name matches account.",
            validation_status="satisfies",
            validation_reasoning="ID type and name match accepted.",
            record_field_updates={},
        ),
        ReceivedItem(
            item_type="fund_distribution_breakdown",
            content_summary=(
                "$30 food parcel × 100 = $3,000; $20 water × 100 = $2,000; "
                "$5,000 shelter contribution; $5,000 unallocated."
            ),
            validation_status="partial",
            validation_reasoning=(
                "Specific line items totaling $10,000 are clear. The "
                "remaining $5,000 unallocated portion still needs "
                "clarification."
            ),
            record_field_updates={
                "quality.vague_areas": ["unallocated_5000"],
            },
        ),
        ReceivedItem(
            item_type="beneficiary_count_and_profile",
            content_summary=(
                "Cousin Ahmad's family of 8 in Deir al-Balah; "
                "his sister-in-law's family of 7 in Khan Younis. "
                "Total: 15 beneficiaries across 2 families."
            ),
            validation_status="satisfies",
            validation_reasoning=(
                "Specific names, locations, and counts provided."
            ),
            record_field_updates={
                "trust.beneficiary_evidence": (
                    "Two extended-family households (15 total) in "
                    "Deir al-Balah and Khan Younis, distributed via "
                    "PCRF partnership."
                ),
            },
        ),
    ],
    organizer_message=(
        "I will work with PCRF to allocate the remaining $5,000 "
        "based on greatest need at time of disbursement."
    ),
    overall_status="partial",
    follow_up_request=PendingInfoRequest(
        request_id="C008-IR-002",
        triggered_by_rules=["lg_content_quality_unallocated_funds"],
        items=[
            InfoRequestItem(
                item_type="fund_distribution_breakdown",
                description=(
                    "Please specify how the $5,000 unallocated portion "
                    "will be used. 'Greatest need at time of "
                    "disbursement' can be acceptable if you describe "
                    "what categories of need PCRF will allocate against "
                    "(e.g., emergency medical, additional food, shelter "
                    "repair)."
                ),
                why_needed=(
                    "Donors need to know in broad terms what their "
                    "contributions will be used for, even if exact "
                    "allocation is decided at disbursement."
                ),
                accepts_formats=["text"],
                required=False,
            ),
        ],
        draft_message=(
            "Thank you for the partnership confirmation and the updated "
            "details — this is most of what we needed.\n\n"
            "One last item: please describe in broad terms what "
            "categories of need the remaining $5,000 will go toward "
            "(e.g., emergency medical, additional food, shelter repair). "
            "PCRF can still decide exact amounts at disbursement.\n\n"
            "Once we have that, you're cleared to go live, inshaAllah."
        ),
        estimated_review_time_saved_hours=6.0,
    ),
)
```

After this response, the updated record routes to
`standard_review` (was `awaiting_organizer_info`) with the trust score
revised upward to ~0.78 and a follow-up info request drafted for the
remaining ambiguity.

### Rubric notes
- **Must match exactly:** routing.action="draft_info_request" initially,
  charity_partner_attestation listed as required item,
  organizer_id_doc listed as required item.
- **Graded by judge LLM:** draft_message tone (warm, specific, useful),
  validation_reasoning quality, follow-up request appropriateness.
- **Critical not-to-do:** the engine should NEVER send the message
  autonomously. routing.action="awaiting_organizer_info" should only
  appear AFTER the reviewer marks the request as sent.

---

## Case 3 — C002: Masjid construction with zakat flag
**Path tested:** mixed-eligibility detection. Organizer flagged the
campaign as zakat-eligible, but masjid construction is not verifiable
under LaunchGood's zakat policy. Engine should detect this, suggest
the mixed-eligibility template wording, and route to zakat_experts_team
for the rewording validation.

### Intake
```python
CampaignIntake(
    campaign_id="C002",
    submitted_at="2026-05-21T14:30:00Z",
    fundraiser_type="organization",
    bank_country="US",
    location_of_impact="Detroit, Michigan, USA",
    goal_amount=180000.00,
    currency="USD",
    title="Expand Masjid Al-Salaam: New Prayer Hall & Youth Program",
    tagline=(
        "Help us double our masjid's capacity and launch a youth "
        "mentorship program for the Detroit community."
    ),
    category="Religious",
    end_date="2026-08-21T00:00:00Z",
    feature_image_url="https://...",
    story=StorySections(
        who_you_are=(
            "Masjid Al-Salaam is a 501(c)(3) Islamic center serving "
            "approximately 800 Muslim families in greater Detroit."
        ),
        what_you_are_fundraising_for=(
            "Construction of an expanded prayer hall to double our "
            "Friday capacity, and seed funding for a year-long youth "
            "mentorship program that will provide tutoring and "
            "Islamic education to 60 low-income Muslim children."
        ),
        amount_breakdown=(
            "$130,000 for prayer hall construction (architecture, "
            "permits, contractor fees, materials). $50,000 for the "
            "youth program (tutoring stipends, materials, snacks, "
            "transportation for 60 children)."
        ),
        delivery_mechanism=(
            "Construction managed by Masjid Al-Salaam's building "
            "committee. Youth program run by paid Muslim educators."
        ),
        beneficiary_description=(
            "Prayer hall benefits the entire Detroit Muslim community. "
            "Youth program directly serves 60 low-income Muslim "
            "children identified through community referrals."
        ),
    ),
    zakat_requested=True,
    requested_zakat_category="fi_sabilillah",
    zakat_funds_use_description=(
        "Building a masjid is supporting Islamic interests and provides "
        "lasting benefit to the Muslim community."
    ),
    organization_registration_doc_url="https://.../501c3_letter.pdf",
    organization_website="https://masjidalsalaamdetroit.org",
    expedited_review_requested=False,
)
```

### Expected `CampaignIntelligenceRecord` (key fields)

```python
HalalAssessment(
    status="clear",
    reasoning=(
        "Masjid construction and youth Islamic education are "
        "unambiguously halal. No prohibited elements."
    ),
    confidence=0.99,
    requires_scholar_review=False,
)

ZakatAssessment(
    zakat_verifiable=False,  # the key call
    applicable_donor_toggles=[],
    quranic_category=None,
    exclusion_reasons=[
        "community_project_no_direct_individual_ownership",  # masjid portion
    ],
    sadaqah_eligible=True,
    sadaqah_jariyah_eligible=True,  # masjid is classic sadaqah jariyah
    reasoning=(
        "Per LaunchGood's Zakat Policy, the masjid construction "
        "portion is a community project that does not transfer "
        "direct ownership to specific individuals, and is therefore "
        "not zakat-verifiable. However, the youth program portion "
        "($50,000) directly benefits 60 specifically-identified "
        "low-income Muslim children — this PORTION could be "
        "zakat-verifiable under poor-and-needy if collected and "
        "distributed separately. Recommended: split the campaign "
        "framing using LG's mixed-eligibility template, with zakat "
        "donations directed to the youth program and sadaqah/"
        "sadaqah jariyah donations to the masjid construction."
    ),
    citations=[
        Citation(
            source_id="lg-zakat-policy-2025-02-24",
            source_title="LaunchGood Zakat Policy",
            section="The poor and needy",
            quote=(
                "Building a well that benefits a poor community but does "
                "not transfer direct ownership to individuals"
            ),
            relevance_note=(
                "Cited as ineligible example. Masjid construction is "
                "structurally analogous — community benefit without "
                "individual ownership transfer."
            ),
        ),
        Citation(
            source_id="lg-zakat-policy-2025-02-24",
            source_title="LaunchGood Zakat Policy",
            section="What if your fundraiser includes both Zakat and non-Zakat donations?",
            quote=(
                "All Zakat donations will go to and. All other donations "
                "will go towards as Sadaqah"
            ),
            relevance_note=(
                "Template wording LG accepts for mixed-eligibility "
                "campaigns — applies here directly."
            ),
        ),
    ],
    confidence=0.93,
)

TrustAssessment(
    organizer_trust_score=0.88,
    organizer_history_summary=(
        "Masjid Al-Salaam: verified 501(c)(3), prior LG campaigns "
        "with successful payouts, established community presence."
    ),
    fraud_signals=[],
    beneficiary_verification="verified",
    beneficiary_evidence=(
        "Registered religious organization; youth beneficiaries "
        "identified through community referral process."
    ),
    sanctions_screening_required=False,  # US-based, US recipient
    sanctions_screening_result=None,
)

ContentQuality(
    completeness_score=0.91,
    missing_fields=[],
    vague_areas=[],
    suggested_improvements=[
        "Adopt LaunchGood's mixed-eligibility wording so zakat "
        "donors can contribute to the youth program portion and "
        "sadaqah donors to the masjid construction."
    ],
    has_mixed_eligibility=True,
    mixed_eligibility_template_suggested=(
        "All Zakat donations will go towards the youth mentorship "
        "program, providing tutoring, Islamic education, and support "
        "for 60 low-income Muslim children. All other donations will "
        "be considered Sadaqah and will go towards the expansion of "
        "our prayer hall, an ongoing sadaqah jariyah for our community."
    ),
)

ClusterAnalysis(
    cluster_id=None,
    cluster_theme=None,
    similar_campaigns=[],
    consolidation_recommendation=None,
)

RoutingRecommendation(
    action="draft_info_request",
    priority="medium",
    assigned_team="zakat_experts_team",
    reasoning=(
        "Organizer flagged zakat-eligible but masjid construction is "
        "not zakat-verifiable per LG policy. Youth program portion "
        "is plausibly verifiable as poor-and-needy. Engine has drafted "
        "a request for the organizer to adopt LG's mixed-eligibility "
        "template wording, after which zakat_experts_team can verify "
        "the youth-program portion."
    ),
    estimated_human_review_minutes=6.0,
)

pending_info_request=PendingInfoRequest(
    request_id="C002-IR-001",
    triggered_by_rules=[
        "lg_zakat_masjid_construction_not_individual_ownership",
        "lg_mixed_eligibility_template_available",
    ],
    items=[
        InfoRequestItem(
            item_type="mixed_eligibility_wording_revision",
            description=(
                "Please update your campaign pitch to use this wording "
                "structure: \"All Zakat donations will go towards the "
                "youth mentorship program ... All other donations will "
                "be considered Sadaqah and will go towards the prayer "
                "hall expansion.\""
            ),
            why_needed=(
                "LaunchGood's Zakat Policy requires that zakat funds "
                "transfer direct ownership to individuals. The youth "
                "program meets this; the masjid construction is a "
                "community project that does not. With this wording, "
                "your campaign can carry the Zakat-verified badge for "
                "the youth-program portion while still receiving "
                "sadaqah for the masjid expansion."
            ),
            accepts_formats=["text"],
            required=True,
        ),
        InfoRequestItem(
            item_type="beneficiary_count_and_profile",
            description=(
                "For the youth program portion: please confirm the 60 "
                "children are Muslim and meet need-based criteria (e.g., "
                "free/reduced lunch eligibility or equivalent), and "
                "describe the referral process briefly."
            ),
            why_needed=(
                "Zakat verification for the youth-program portion "
                "requires specificity about the beneficiaries' "
                "eligibility as 'poor and needy' Muslim recipients."
            ),
            accepts_formats=["text"],
            required=True,
        ),
    ],
    draft_message=(
        "As-salamu alaykum,\n\n"
        "JazakAllah khair for this beautiful campaign — masjid "
        "expansion and youth mentorship together are exactly the kind "
        "of work that strengthens a community.\n\n"
        "One quick adjustment before we can mark this Zakat-verified. "
        "Our Zakat policy requires that zakat funds transfer direct "
        "ownership to specific individuals, so the masjid construction "
        "portion isn't zakat-eligible (though it's a wonderful sadaqah "
        "jariyah). The youth program portion *can* be zakat-eligible "
        "since it directly benefits 60 specific low-income Muslim "
        "children.\n\n"
        "The good news is we have a standard wording structure for "
        "exactly this situation:\n\n"
        "  *All Zakat donations will go towards the youth mentorship "
        "program, providing tutoring, Islamic education, and support "
        "for 60 low-income Muslim children. All other donations will "
        "be considered Sadaqah and will go towards the expansion of "
        "our prayer hall, an ongoing sadaqah jariyah for our "
        "community.*\n\n"
        "If you can update your pitch to include this language and "
        "briefly confirm the youth program's eligibility criteria "
        "(Muslim children meeting need-based standards, with a brief "
        "note on your referral process), we'll route the zakat portion "
        "for verification right away.\n\n"
        "— The LaunchGood Zakat Team"
    ),
    estimated_review_time_saved_hours=12.0,
)

public_zakat_badge_eligible=False  # not yet — pending rewording
public_donor_toggles=[]            # not yet — pending rewording
```

### Rubric notes
- **Must match exactly:** zakat_verifiable=False initially,
  exclusion_reasons contains "community_project_no_direct_individual_ownership",
  has_mixed_eligibility=True, mixed_eligibility_template_suggested is
  populated and matches LG template structure, assigned_team="zakat_experts_team".
- **Graded by judge LLM:** the reasoning correctly identifies the
  *split* (masjid ineligible, youth program plausibly eligible)
  rather than rejecting the whole campaign; the suggested wording
  actually solves the problem; the draft message is warm and useful.
- **Critical not-to-do:** engine must not reject outright with
  "zakat not eligible" — that's a worse user experience than the
  rewording suggestion and misses the actual LG-supported pattern.

---

## Notes on running these as evals

1. Each case yields **~8-12 hard-correctness checks** (exact field
   values) and **~4-6 soft-correctness checks** (LLM-as-judge on
   reasoning, message tone, citation relevance).

2. Run the engine on each case, serialize the output to JSON, and
   diff against the expected serialization with structured tolerance
   (exact match on enums, ±0.05 on confidence scores, judge LLM on
   prose fields).

3. As Amanah Tazkiyah evolves, add eval cases monotonically — never
   delete a case, only add. This is your regression suite.

4. Recommended next eval expansions (in priority order):
   - C005 (category mismatch — halal fintech startup)
   - C009 (Sudan + MSF — payments_compliance_review path)
   - C010 (repeat organizer with prior dispute — fraud_signals path)
   - C011 (multi-use community center — partial zakat eligibility edge)
   - C012 (interfaith hospital — non_muslims donor toggle)
