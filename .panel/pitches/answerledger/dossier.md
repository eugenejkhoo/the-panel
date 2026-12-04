# Pitch dossier: AnswerLedger

> A done-for-you desk that completes vendor security questionnaires for small SaaS firms in 3 days, every answer cited and signed off by the client.

**Stage:** idea · **Idea id:** `answerledger`

## The customer

B2B SaaS firms with 10–150 staff and no dedicated security team, whose enterprise deals stall in vendor security review. Buyer is the CTO or head of sales. Primary target: firms without a Vanta/Drata/Conveyor questionnaire add-on; secondary (capped below 50% of customers): firms that have the add-on but want someone to run it.

## The problem

Enterprise buyers send security questionnaires (CAIQ, SIG, custom Excel/Word/portal forms, often 250+ questions) before signing. In a small SaaS firm a senior engineer or the CTO answers them by hand, which takes hours per questionnaire and delays deals. Software tools draft answers, but someone inside the firm still has to check, chase evidence, fill portals and keep answers current. The size of the delay and the monthly volume per firm are assumed, not yet measured.

## The solution

A productized service, delivered by AI agents plus a human reviewer. Intake → parse the questionnaire → retrieve from the client's approved answer library and documents (SOC 2 report, policies) → draft each answer with a citation and a confidence colour (green = approved library answer, amber = built from documents, red = no source, asked of the client, never guessed) → contradiction check → human review → client e-signs every answer → we write back and submit via client-delegated MFA guest accounts → library updated with approver, source and expiry. We never attest. Off-the-shelf stack in Q1 (Google Workspace, Claude models via Bedrock or a zero-retention API, ~500 lines of Python, 1Password); own software (review queue, expiry alerts, template detectors, a cross-client map of recurring buyer questionnaires) only after 5 customers repeat the workflow.

## Revenue model

Monthly retainer: USD 1,500/month for up to 4 questionnaires, USD 1,000 setup, 6-month first term or annual prepay (10% off). USD 400 paid pilot (one questionnaire in 72 hours). USD 250 rush fee above a weekly intake cap. Fallback if volume is low: per-questionnaire pricing with a monthly minimum. Estimated delivery cost USD 283 per customer per month at first, falling to ~USD 133 once the library covers 80% of questions; model tokens are 3–12% of unit cost.

## Go-to-market

January 2027 two-week test: 300 cold emails in batches of 50 to SOC 2-badged SaaS firms, a 20-prospect volume screen, the USD 400 pilot offer, and calls with 30 fractional CISOs and SOC 2 auditors as referral partners (USD 250 fee per new retainer). Go/no-go on 15 Jan 2027: ≥2% positive replies, ≥1 paid questionnaire, typical volume ≥2 questionnaires/month, review ≤280 minutes, ≥10 of 20 prospects qualify. Collect reviews from the first customer to show up in review sites and AI-search shortlists.

## Competition (founder's view)

Compliance platforms with AI questionnaire answering: Vanta (25/yr on Plus, 144/yr on Professional; Customer Trust Agent launched Mar 2026, claimed end-to-end), Drata (up to 100), Conveyor (Business from ~USD 9.6k/yr). Done-for-you services: SecurityPal (reported ~USD 10k/yr, concierge teams), Voss (USD 990 per 300 questions). RFP/answer tools from USD 29–899/month. Trust centres (Drata claims a 74% drop in questionnaire volume; Secureframe says 70% of organisations still rely heavily on questionnaires).

## Team

One founder, fully remote, working full-time from January 2027 (assumed). Founder skills are unverified: software and AI-agent building is inferred from their code repository; security literacy (reading a SOC 2 report, spotting an unsupported 'yes') must be confirmed by 11 Dec 2026. First hire: part-time contractor reviewer (~USD 1.8k/month) in July 2027; second reviewer around Dec 2027–Jan 2028.

## The ask

No specific ask. Panelists set their own terms. No raise planned: bootstrapped, at most USD 15k of the founder's capital at risk, no venture funding before profit. Panel bids are hypothetical.

## Evidence (cite these ids)

Grades: 0 = Founder claim · 1 = Anecdote / prototype · 2 = First-party data · 3 = Third-party verified

| ID | Grade | Claim | Source |
|---|---|---|---|
| D1 | 1 | Vanta caps AI questionnaire automation at 25 a year (Plus) and 144 a year (Professional); an AWS Marketplace listing prices the module at USD 10k for 144 a year. Drata covers up to 100. | vendr.com/marketplace/vanta; aws.amazon.com/marketplace/pp/prodview-5ophamrbfxt44; drata.com/pricing (2026, search snippets) |
| D2 | 1 | Vanta launched a 'Customer Trust Agent' on 19 Mar 2026 that it says handles inbound questionnaires end to end. | vanta.com/resources/vanta-delivers-customer-trust-agent (vendor claim) |
| D3 | 1 | Done-for-you questionnaire services exist: SecurityPal reportedly from ~USD 10k/yr; Voss USD 990 per 300 questions. | vendr.com/marketplace/securitypal; voss-intelligence.pages.dev/services/vendor-questionnaire (2026, unverified) |
| D4 | 1 | AI-native products priced above USD 250/month keep about 70% of revenue a year; under USD 50/month, 23%; median AI-native about 40%. | chartmogul.com/reports/saas-retention-the-ai-churn-wave (Dec 2025 data, secondary coverage) |
| D5 | 1 | Generic AI-automation freelance work on Upwork has a median of USD 15–30/h, so generic 'AI automation' services are commoditised. | uphunt.io/blog/upwork-ai-consultant-hourly-rate-2026-data (2026) |
| D6 | 1 | Cold email reply rates average 3.4–4.5% in 2026 and fall to ~0.8% when under 70% of emails reach the inbox; batches under 50 reply at 5.8%. | instantly.ai, belkins.io, smartlead.ai benchmark posts (2026, tool vendors) |
| D7 | 1 | Secureframe's 2026 benchmark says 70% of organisations still rely heavily on questionnaires; Drata claims trust centres cut volume by 74%. | secureframe.com/blog/what-is-a-trust-center; drata.com/learn/assurance/reduce-security-questionnaires |
| D8 | 3 | Model list prices (USD per million tokens, in/out): Haiku 5.5 0.10/0.50, Sonnet 5.5 2/10, Opus 5.5 4/20 — tokens are a small share of delivery cost. | platform.claude.com/docs/en/about-claude/pricing (read 2026-12-04) |
| D9 | 0 | Estimated delivery cost per customer per month: ~USD 283 at first (280 review minutes), ~USD 133 once the answer library covers 80% of questions. | Agent Council Tech Advisor estimate, .agent-council/runs/2026-12-04-1039-2027-venture/rounds/research/r1-tech-advisor.md |
| D10 | 0 | Financial model: June 2027 profit ~USD 14.5k before founder draw at ~USD 13k MRR; USD 30k MRR with 21 customers by Dec 2027; max cash at risk USD 3.6–9k. | Agent Council Operator model, .agent-council/runs/2026-12-04-1039-2027-venture/dossier.md section 6 |
| D11 | 0 | Demand: small SaaS firms receive at least 2 questionnaires a month and will pay USD 1,500/month for a done-for-you service. | founder (untested; the January screen tests it) |

## Assumptions (unverified, not citable)

- The founder works full-time from 4 Jan 2027, can build simple software and AI pipelines, and can judge security answers (all unverified).
- The founder has USD 15k of business capital plus about 9 months of living costs.
- Target firms receive at least 2 questionnaires a month on average.
- Half of USD 400 pilots convert to a USD 1,500/month retainer.
- E&O insurance covering drafting errors is available for at most USD 4k a year (estimate ~USD 3k).
- Client contracts allow using models via zero-retention or Bedrock, and storing question text (not answers) in a cross-client map.
- Answer-library hit rate reaches 80% by each customer's second month, cutting founder review to 3 h or less per customer per month.
- Churn is about 3–3.7% a month after the 6-month first term.
- Partners (fractional CISOs, SOC 2 auditors) refer customers for a USD 250 fee.

## The prototype

**Project folder:** `/home/user/the-panel` (you may Read/Glob/Grep it)

No AnswerLedger prototype exists. This repository holds the Agent Council and The Panel tooling; the AnswerLedger plan was produced by an Agent Council run on 2026-12-04 and lives in .agent-council/runs/2026-12-04-1039-2027-venture/ (dossier, decision log, transcript, member round files with sources).

**Key files:**
- `.agent-council/runs/2026-12-04-1039-2027-venture/dossier.md`
- `.agent-council/runs/2026-12-04-1039-2027-venture/decision-log.md`
- `.agent-council/runs/2026-12-04-1039-2027-venture/rounds/research/r1-researcher.md`
- `.agent-council/runs/2026-12-04-1039-2027-venture/rounds/build_out/r1-operator.md`
- `.agent-council/runs/2026-12-04-1039-2027-venture/rounds/build_out/r1-critic.md`
