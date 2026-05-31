# Amanah Tazkiyah — 5-minute walkthrough script

Record against the live deployed site: **https://amanah-tazkiyah.vercel.app**

Before you hit record:
- Open the URL in a clean Chrome window — no other tabs, bookmarks bar hidden.
- ⌘+ twice to bump font size (the parchment design is small at 100%).
- ⌘⇧5 → Options → Microphone = MacBook Pro Mic, Show Mouse Clicks = on.
- Notifications off (DND).
- AirPods or wired headphones for clean voice.
- Do one 30-second dry pass — open URL, click queue → C002 → C008 → cluster → auto-decisions — confirm nothing's broken. **Then record.**

Pacing note: the dense moments are C008's "drafted but didn't send" and C002's "rewrite, not reject." Let those breathe. Don't sprint.

---

## 0:00 — 0:25 · Cold open on the queue

*(land on the operator queue, scroll once)*

> "This is Amanah Tazkiyah, a campaign-review engine I built for LaunchGood. Every fundraiser passes through nine assessment modules at intake — halal, zakat, trust, content quality, crisis-cluster detection — running in parallel. What an operator sees here is the residue: the cases that actually need a human."
>
> "Eleven actionable items, plus one that the engine already approved autonomously — I'll come back to that. The crisis cluster banner at the top is the engine noticing two Gaza-relief campaigns showing up in the same 48-hour window."

→ Click the cluster banner.

## 0:25 — 1:00 · Cluster view — same crisis, different verification paths

*(land on /operator/cluster/gaza_emergency_relief_2026_05)*

> "Two campaigns, both Gaza, both this week. A grassroots collective with vague delivery, and a personal fundraiser sending money to a cousin's account. The engine surfaces them together instead of letting them collide in a generic queue."

*(hover the items — pause, don't click yet)*

> "Notice what's missing here: Islamic Relief's Gaza campaign — same crisis, same region, submitted the same hour. It's not in the cluster because the engine already auto-approved it. Verified UK Charity Commission registration, twenty-five-year Gaza presence, partner corridor pre-approved — every condition for autonomous action held, so it fired. A human will sample-check it later. I'll show that in a moment."

→ Click C008.

## 1:00 — 2:15 · C008 — the "engine drafted, didn't send" beat

*(land on campaign detail)*

> "C008. Personal Palestinian-American organizer, family in Gaza, no charity partner. Look at the trust card."

*(scroll to trust assessment)*

> "Engine flagged the fraud signal — personal fundraiser in a high-risk humanitarian corridor requires partner attestation per LaunchGood policy. Sanctions screening flagged, not blocked, because Gaza routes through payment-compliance review. Beneficiary verification: unverified — single-family, identified by relationship only."

*(scroll to content quality)*

> "Quality module pulled out three vague areas in the organizer's own words: 'whatever can be raised,' 'about fifteen people,' 'send funds directly to my cousin's account.' Completeness 0.42."

*(scroll to routing card — the dark panel)*

> "And this is the design principle in action. The engine *could* auto-send the info request — the partner-attestation rule is mechanical, written into LaunchGood policy. But the content-quality gaps are judgment calls. What does 'specific enough' mean? So the engine drafted the message, marked it not-auto-send-eligible, and routed it to operator draft review. A reviewer reads the draft, edits one paragraph if needed, ships it. That's the difference between *AI does the work* and *AI does the parts that don't need judgment*."

*(scroll to the drafted info request)*

> "The message itself opens with as-salamu alaykum, acknowledges the family situation, lists what's needed and why, and offers a partner introduction. Not a form letter."

## 2:15 — 3:15 · C002 — the rewrite-not-reject beat

→ Back to queue, click C002.

> "C002 — Detroit masjid expansion plus a youth mentorship program. Organizer flagged the whole thing as zakat-eligible under *fi sabilillah*. Under LaunchGood's policy, masjid construction is not zakat-verifiable — funds don't transfer ownership to specific individuals."

*(scroll to zakat card)*

> "A naive review would reject the zakat designation. What the engine did instead..."

*(scroll to content quality, focus on the mixed-eligibility template block)*

> "...it noticed the split. The youth-program portion *is* zakat-verifiable as poor-and-needy: sixty named low-income Muslim children. So the engine produced LaunchGood's exact mixed-eligibility template wording, ready to paste in. 'All Zakat donations will go towards the youth mentorship program... all other donations will be considered Sadaqah and will go towards the prayer hall.' The organizer keeps the campaign live, donors see accurate toggles, zakat integrity is preserved. This is the move that turns a rejection into a rewrite."

*(briefly expand a citation — 4-5 seconds)*

> "Every claim cited back to the LaunchGood Zakat Policy, with the wording quoted directly."

## 3:15 — 4:00 · Auto-decisions audit — the autonomous action

→ Operator nav → Auto-decisions.

> "Here's that auto-approved campaign I mentioned. C006 — Islamic Relief, Gaza. The engine took the action: halal clear at 0.99 confidence, zakat verifiable at high confidence, trust score 0.96, sanctions corridor pre-cleared via verified partner, content quality 0.94, no consolidation candidates. Every auto-approve condition held. The engine acted, logged the reasoning, and the campaign went live."

*(let the reasoning text show on screen for 3-4 seconds)*

> "Every autonomous action lands in this feed. Auto-approved, auto-rejected, auto-sent info requests. The reasoning is preserved. A sampled subset gets human spot-check. The engine acting autonomously isn't a black box — it's a colleague whose work is reviewable."

## 4:00 — 4:40 · The three principles

→ Cut to a single still — open `architecture.html` from the repo in a browser, full-screen.

Voiceover over the still:

> "Three principles run through this. One: the engine never sends autonomously unless every triggering rule is in a mechanical-policy frozenset and every module's confidence is above 0.90. The constants in `schema.py` are the gate. The model's own claim isn't trusted — orchestration re-validates it. Defense in depth."
>
> "Two: zakat verification authority always stays with LaunchGood's Zakat Team. The engine recommends with citations. It never decides. UI labels reflect that — 'zakat assessment,' 'recommendation,' never 'approved for zakat.'"
>
> "Three: every claim is traceable. Citations on every assessment field. Field updates carry provenance. Autonomous decisions are sampled into an audit feed for human spot-check. The engine never makes a move you can't unwind."

## 4:40 — 5:00 · Close

> "Built across two and a half days. The full pipeline runs in roughly two-and-a-half seconds per campaign. End-to-end cost: about fifteen cents. The code, the eval suite — three hand-graded cases all passing hard-correctness checks — and the live demo are linked in the cover letter. JazakAllah khair for watching."

---

## Backup beats (use if a section runs short)

- **C005 — halal-fintech "donation" startup.** Routes to recommend-reject. Cause is halal but structurally wrong for a donation platform — equity raise dressed as crowdfunding. Demonstrates the `out_of_scope` halal verdict.
- **C001 — Karachi widow's dialysis.** Routes to zakat-experts review. Clear poor-and-needy case, but the engine flagged the third-party-payment delivery as needing operator confirmation. Demonstrates the conservative-when-uncertain default.
- **C012 — Lagos interfaith hospital.** Mixed-population beneficiary (55% Muslim, 40% Christian). Demonstrates the *non_muslims* donor toggle nuance.

## Cuts to avoid
- Don't read the engine's reasoning prose verbatim — paraphrase. The audience will pause if they want to read.
- Don't explain LangGraph or the model choice. Stay in the user's frame: what they see, what it means for the reviewer's day.
- Don't apologize for the prototype. It is what it is.

## After recording
- Trim the first 1–2s and the last 1–2s (head/tail).
- If using Loom: share dialog → set to **Unlisted** before pasting the URL anywhere.
- If using QuickTime + YouTube: upload, set Visibility = **Unlisted**, copy the share link.
- Paste the URL into the PDF cover letter alongside the live-demo link and the GitHub link.
