---
source_id: lg-zakat-policy-2025-02-24
source_title: LaunchGood Zakat Policy
madhhab: none
tier: 1
authority_level: highest
applies_to_categories: [poor_and_needy, community_welfare, new_muslims, religious_support, non_muslims]
source_url: https://www.launchgood.com/zakatpolicy
published: 2025-02-24
---

> VERIFIED 2026-05-28 against launchgood.com/zakatpolicy (updated 24 February 2025). Verbatim passages below are quoted from the live policy; the engine may cite them directly. Policy researcher: Shaykh Omar Baig. Madhhab reviewers: Mufti Wahajuddin (Hanafi), Shaykh Ma'an Dabbaagh (Maliki), Shaykh Ibrahim Khidr (Shafi'i), Shaykh Abdullah Ashraf (Hanbali).

## Overview and authority

LaunchGood's Zakat Policy governs which campaigns on the platform are eligible to receive Zakat donations and how Zakat funds are routed once collected. Zakat verification authority rests with LaunchGood's Zakat Team; the policy defines the rules they apply. A campaign may be eligible for Zakat in whole, in part, or not at all, and Zakat-eligible campaigns are surfaced to donors with the appropriate eligibility indication. The policy is grounded in the eight Quranic categories of Zakat recipients and was developed in consultation with qualified scholars across the four Sunni schools, with a contemporary reading applied to the *fi sabilillah* category.

## The eight categories of Zakat (asnaf)

Zakat is owed only to the eight categories of recipients named in the Quran (Surah at-Tawbah 9:60):

1. **Al-fuqara** — the poor.
2. **Al-masakin** — the needy.
3. **Al-amilina alayha** — those employed to administer/collect Zakat.
4. **Al-mu'allafa qulubuhum** — those whose hearts are to be reconciled.
5. **Fi ar-riqab** — to free those in bondage/captivity.
6. **Al-gharimin** — those in debt.
7. **Fi sabilillah** — in the cause of Allah.
8. **Ibn as-sabil** — the wayfarer / stranded traveler.

LaunchGood maps the categories it operationally verifies onto five donor-preference toggles (below). Categories that cannot be reliably verified on a crowdfunding platform — for example *al-amilina alayha* (Zakat administrators) and *fi ar-riqab* (freeing captives) in their classical form — are not offered as standalone campaign-eligibility paths and are excluded from donor toggles.

## Donor-preference toggles

LaunchGood lets a donor direct their Zakat by category preference. The five toggles, with the policy's verbatim validity statements:

- **(1) Poor and Needy** — "Valid recipients according to all classical and contemporary scholars" (al-fuqara / al-masakin).
- **(2) Community Welfare** — "Valid recipients according to many contemporary interpretations" (the contemporary reading of fi sabilillah).
- **(3) New Muslims** — "Valid recipients according to Shafi'is, Hanbalis, and many contemporary interpretations" (mu'allafa al-qulub, new converts).
- **(4) Religious Support** — "Valid recipients according to many contemporary interpretations".
- **(5) Non-Muslims** — "Valid recipients according to Malikis, Hanbalis and many contemporary interpretations" (mu'allafa al-qulub, non-Muslims whose hearts are to be reconciled).

A campaign is matched to one or more toggles based on its verified beneficiaries and use of funds. The engine maps each toggle to `applies_to_categories`: `poor_and_needy`, `community_welfare`, `new_muslims`, `religious_support`, `non_muslims`.

## Poor and needy: funds must go directly to individuals

For the poor-and-needy category, Zakat must reach eligible individuals as a transfer of ownership (tamlik). The policy's verbatim rule:

> "Funds must go directly to the individual, either as cash or goods—unlike community projects (like building wells) that do not directly transfer ownership to individuals."

Community projects, infrastructure, institutional overhead, and general operating costs do **not** qualify under the poor-and-needy toggle, because the recipient must take ownership of the Zakat. A campaign that funds buildings, programs, or shared facilities cannot collect poor-and-needy Zakat even if those facilities ultimately benefit poor people; such uses may instead fall under community welfare (fi sabilillah) if they meet that toggle's criteria, or be funded by Sadaqah.

## Fi sabilillah: the contemporary position and community welfare

Classically, *fi sabilillah* was read narrowly (primarily armed struggle in the path of Allah). LaunchGood follows the **contemporary scholarly position**, associated with Shaykh Yusuf al-Qaradawi, which broadens *fi sabilillah*. Per the policy, LaunchGood verifies fi-sabilillah campaigns "if they: Alleviate poverty or improve health for needy Muslims. Promote Islamic interests in areas where Muslims are a minority and are in dire need." This covers poverty alleviation programs, community welfare, da'wah, and religious infrastructure, particularly in minority-Muslim contexts. This contemporary reading is the basis for the **community welfare** and **religious support** toggles. Where classical fiqh and LaunchGood policy diverge on the scope of fi sabilillah, the engine defers to LaunchGood policy and notes the divergence.

## Mu'allafa al-qulub: new Muslims and non-Muslims

The fourth category — those whose hearts are to be reconciled — supports the **new Muslims** and **non-Muslims** toggles. The schools differ on whether this category remains active today (the Hanafi position holds it lapsed after the Prophet's lifetime; Maliki, Shafi'i, and Hanbali positions retain it under conditions). LaunchGood permits campaigns serving new Muslims (to strengthen their faith) and, under defined conditions, non-Muslims whose hearts are to be reconciled toward Islam. Where a campaign relies on this category, the engine surfaces the relevant madhhab positions alongside the LaunchGood determination.

## Mixed-eligibility campaigns and the template wording

Many campaigns mix Zakat-eligible and non-Zakat-eligible uses of funds — for example a masjid construction project (not poor-and-needy eligible) bundled with a direct-relief fund for needy families (poor-and-needy eligible). Rather than reject such a campaign, LaunchGood separates the funds at the donation layer using a standard template that splits Zakat from Sadaqah:

> "All Zakat donations will go towards [Zakat-eligible use]. All other donations will be considered Sadaqah and will go towards [non-Zakat use]."

The policy's own worked example (verbatim): "All Zakat donations will go towards orphan sponsorship and providing food. All other donations will be considered Sadaqah and will go towards building the mosque."

The organizer applies this wording, and the platform separates the Zakat pool (directed to the eligible use) from general/Sadaqah donations (directed to the remaining uses). This is the preferred resolution for mixed-eligibility campaigns: the campaign stays live, donors choose, and Zakat integrity is preserved. The engine's content-quality module must emit this exact template pattern in its `template_wording_suggestion` rather than recommending rejection.

## Exclusions and what LaunchGood does not verify as Zakat-eligible

The following are **not** Zakat-eligible under the policy:

- Community projects, buildings, or institutional overhead funded under the **poor-and-needy** toggle (these require direct individual ownership; they may qualify under community welfare instead).
- Campaigns whose beneficiaries fall outside the eight categories.
- Uses that cannot be verified to reach eligible recipients.
- Categories LaunchGood does not operationally offer (e.g., classical *al-amilina alayha* and *fi ar-riqab*).

When a campaign is not Zakat-eligible, donors may still give Sadaqah. The engine never issues a Zakat "verdict"; it produces a recommendation with citations for the LaunchGood Zakat Team to confirm.

## Donor transparency and the Zakat indication

Eligible campaigns display a Zakat eligibility indication so donors know their Zakat will be correctly applied. The public-facing badge and donor toggles are derived from the underlying verified assessment, never reasoned independently. LaunchGood's labels avoid declaring a campaign "approved for Zakat"; the surface language reflects a recommendation confirmed by the Zakat Team.
