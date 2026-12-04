# Decision log

Topic: Find the best founder-led business to start in 2027 and write its plan. Requirements: one founder can run it fully remotely or virtually; it should reach profit within the first 6 months; then grow to the point of hiring people. No restriction on industry, customer group or demographic.

## Phase 1 · Frame

- **Decision:** Pick one fully remote, founder-led B2B business for 2027. Scope: SMB or professional niches that already have a budget, can be reached remotely, have a recurring pain and pay about USD 500–3k/month. Out of scope: consumer apps, physical stock, licensed professions, location-bound work, marketplaces, audience- or ad-dependent models, high-risk AI uses, and VC funding before profit. **Profit test:** June 2027 operating profit > 0 and April–June combined > 0, before founder pay, also reported after a USD 4k/month founder draw. **Success criteria:**
  1. First paying customer by 2027-02-15; at least 5 by 2027-03-31.
  2. The profit test passes in June 2027, with at least USD 10k net monthly revenue.
  3. Gross margin at least 65%; AI costs at most 15% of revenue.
  4. Leverage: from month 4, founder delivery time is at most 3 h per customer per month and falls every month.
  5. First hire (at least 20 h/week) by 2027-10-31, but only when profit after the founder draw covers the hire's full cost, 3 months of the hire's cost are in cash, and delivery is written down. At least USD 30k monthly revenue by 2027-12-31.
  6. Monthly churn under 3% from month 4. From Q4 2027, no single platform brings more than 50% of revenue and no single customer more than 25%.

  **Checkpoints:** days 30, 60 and 90. Fewer than 3 paying customers, or less than USD 2k monthly revenue, by 2027-03-31 means changing the offer. **Leading hypothesis (not yet decided):** an AI-delivered productized service that turns into software, compared against niche micro-SaaS, AI education and a freelance baseline. The pitch to the seven investor personas is a named deliverable. **Research questions:** 7, as in the Frame vote.
- **Rationale:** The Operator's testable monthly definition of profit, with the Critic's after-draw report beside it, settles whether founder pay counts. All five members independently favoured a B2B niche with an existing budget, where the customer buys an outcome and software does most of the delivery. The Product Leader's leverage metric and the Critic's stricter hire trigger guard against choosing a well-paid job dressed up as a company.
- **Consensus:** Majority with reservations. The Product Leader and the Critic voted AGREE WITH RESERVATIONS, and both reservations are now in the decision above.
- **Dissent:** No blocks. The Critic warned that the 6-month profit rule should be a target with gates along the way rather than a filter that rules ideas out; the checkpoints were adopted for that reason.
- **Confidence:** Medium. The criteria are proposals, not evidence.
- **Open questions:** Everything about the founder is unverified: skills (inferred from the repository), hours, capital and location. This is an autonomous run, so none of it is human-approved.

## Phase 2 · Research

- **Decision:** Record the findings (quick mode: no vote) and carry the following into Strategy.
  1. Generic "AI automation" services are commoditised. Upwork medians are USD 15–30/h. Value lies in owning a measurable outcome in one vertical, priced at USD 500/month or more.
  2. AI products priced above USD 250/month keep about 70% of revenue a year (about 2.9% monthly churn), against about 40% for AI-native products overall. A paid pilot measured against a baseline and human review reduce post-pilot cancellation.
  3. Model tokens are 3–12% of unit cost, and doubling model prices raises unit cost by at most about 12%. Founder or contractor review time is the main cost and the binding limit.
  4. Candidate niches:
     - accounts-receivable follow-up for small B2B service firms: Intuit/QuickBooks agents are absorbing it, and several states require a collection licence;
     - RFP/proposal drafting for small IT and government contractors;
     - white-label bookkeeping prep for bookkeeping firms: Intuit is also absorbing this, and multi-period close is unreliable for agents;
     - vendor security questionnaires: an answer library is needed, and review time is high at first.
  5. Cold email is degraded but workable: 3.4–4.5% replies if more than 70% of emails reach the inbox. AI search and review sites shape shortlists, so warm channels (partners, associations, integration marketplaces) are favoured.
  6. A first contractor costs about USD 500–2,000/month at 20 h/week, depending on region.
  7. Provider terms allow selling a service whose output agents produce, but not reselling API access. The EU high-risk duties move to Dec 2027 and don't apply unless we assess individuals.
- **Rationale:** The Researcher, Critic and Tech Advisor converged independently. The Critic's counter-evidence narrows the leading hypothesis rather than refuting it.
- **Consensus:** Unanimous on the findings. No vote, as quick mode allows.
- **Dissent:** None recorded. The Critic warns that most sources are vendor content seen only as search snippets.
- **Confidence:** Low–medium. Most data comes from vendors, several sources were seen only as snippets because sites were blocked, and there are no primary post-mortem datasets.
- **Open questions:** competitor counts per niche; channel-level conversion and acquisition cost; legal review of collection licensing before any AR offer; whether Colorado enforcement is stayed.

## Phase 3 · Strategy

- **Decision:** Build **AnswerLedger** (working name, trademark unchecked).
  - **What it is:** a done-for-you desk that completes vendor security questionnaires for B2B SaaS firms of 10–150 people with no security team, whose enterprise deals stall in security review.
  - **The service:**
    - Questionnaires are completed within 3 business days. Every answer cites the client's approved answer library.
    - The client signs off every answer, and we never attest.
    - Our liability is capped at fees paid. **E&O insurance must be in force before the first retainer.**
  - **Price and terms:** USD 1,500/month for up to 4 questionnaires, plus USD 1,000 setup. The first term is 6 months, or the client prepays annually. A paid pilot of one questionnaire in 72 hours costs USD 400. A weekly intake cap and a rush fee handle quarter-end peaks. Trust-centre upkeep is included.
  - **Positioning:** we work alongside Vanta, Drata and Conveyor ("answered and submitted for you, not just drafted"). Portals are accessed only through MFA guest accounts the client delegates to us; we never hold the client's own passwords.
  - **Channels:** referrals from SOC 2 auditors, fractional CISOs and GRC-platform partner programmes, plus outbound batches of under 50.
  - **How we build it:** an off-the-shelf stack first. Our own software only after 5 customers repeat the same workflow.
  - **Leverage metric:** the answer-library hit rate, at least 80% by each customer's second month, with review at 3 h or less per customer per month.
  - **Targets:**
    - 7 customers and about USD 10.5k/month by May–June 2027;
    - a contractor reviewer (about USD 1.8k/month) around July 2027;
    - **about USD 30k/month and about 20 customers by December 2027**;
    - in 2028, extend to RFP security sections and due-diligence requests.
  - **January 2-week test:** 300 emails, the USD 400 pilot offer, a question about volume, and a timed CAIQ run. To pass: at least 2% positive replies, at least 1 paid questionnaire, a typical volume of at least 2 questionnaires a month, and review of 280 minutes or less. If only the volume test misses, switch to per-questionnaire pricing with a monthly minimum. If the test fails on other counts, fall back to RFP security and compliance sections for small IT contractors, on flat fees.
- **Rationale:**
  - Round 1 was unanimous: Strategist 80/100 against 70 for RFP drafting; Operator 7 customers for USD 10k at 68–83% margin; Tech Advisor most feasible and most defensible; Critic least fatally flawed.
  - The other options were rejected:
    - RFP drafting takes about 15 founder hours per customer, so it is staffing-like.
    - Bookkeeping prep has about 26% margin, and Intuit is absorbing it.
    - AR follow-up is being absorbed by Intuit and Xero, carries collection-licence exposure, and needs twice the customers.
    - The freelance baseline offers no path to hiring.
- **Consensus:** Majority with reservations. The Product Leader and the Critic voted AGREE WITH RESERVATIONS, and their reservations are now in the decision. **Gate: not human-approved.** The choice depends on the founder's unverified skills, money and risk appetite. The run was autonomous, so it proceeded on the team's recommendation.
- **Dissent:**
  - Fallback: the Operator preferred AR follow-up; the Critic's and Tech Advisor's ranking prevailed.
  - Price: the Product Leader originally proposed USD 1,200 and later accepted USD 1,500.
  - The Critic warns that 300 emails give only about 6 replies at 2%, so the test shows a direction, not proof.
- **Confidence:** Medium. Questionnaire volume per firm, competitor pricing for done-for-you services, and E&O cost are not yet verified.
- **Open questions:**
  - Does the founder have the security literacy to review answers?
  - What does E&O insurance cost?
  - Do trust centres reduce questionnaire volume, as Drata claims (74%)?
  - Is the trademark available?

## Phase 4 · Build-out

- **Decision:** Adopt the Operator's 2027 plan for AnswerLedger, with the Tech Advisor's stack and delivery pipeline and the Critic's risk register.
  - **Founder check by Fri 11 Dec 2026, before any prep spend.** The founder must be able to:
    - read a SOC 2 report and spot an unsupported "yes";
    - contract with and insure a US-facing entity;
    - cover USD 15k of capital plus about 9 months of living costs;
    - work full-time from 4 Jan;
    - sell outbound to CTOs and carry capped liability.

    There must also be no conflict with an employment contract or IP clause.
  - **Prep, 14–23 Dec:**
    - warm up sending domains;
    - set up the entity;
    - have a lawyer draft the MSA, DPA and NDA, with liability capped at fees paid;
    - get E&O quotes;
    - set up the off-the-shelf stack and the security pack;
    - list 300 target firms and 30 partners.
  - **January test:** a 2-week test with a 20-prospect volume screen; go/no-go on 15 Jan.
    - At least 10 of 20 prospects must qualify.
    - With 5–9 qualifying, switch to per-questionnaire pricing with a monthly minimum.
    - With fewer than 5, pivot.
  - **Target customer:** SaaS firms of 10–150 people without a questionnaire add-on. Running a client's own Vanta or Drata module is a secondary segment, capped below 50% of customers.
  - **Plan of record:**
    - first retainer by 15 Feb, with E&O in force, at most USD 4k a year, with wording that covers drafting errors;
    - at least 5 paying customers and at least USD 4k MRR by 31 Mar;
    - by 30 Jun: profit test passed and MRR at least USD 10k (modelled at about 13k); library hit rate at least 80% by each customer's second month; founder review at most 3 h per customer per month. The last two are also conditions for the July hire;
    - first hire in July: a contractor reviewer at USD 1.8k/month;
    - by 31 Dec: MRR at least USD 30k with at least 20 customers;
    - second reviewer around Dec 2027 to Jan 2028.
  - **Budget:** USD 3k one-off and USD 900/month recurring. Cash at risk is USD 3.6–9k, under the USD 15k cap.
  - **Kill/pivot criteria:**
    - checkpoints on days 30, 45, 60 and 90, and in June;
    - any breach or claim pauses new sales;
    - a cumulative loss above USD 7.5k freezes spending; above USD 10k, the business stops.
- **Rationale:** The Operator's model passes the June profit test with about USD 14.5k profit before the founder draw. Cash at risk peaks at USD 3.6–9k. The Tech Advisor's stack costs about USD 105–320/month up to 7 customers. The Critic's register makes platform absorption and volume the top risks. The plan answers both with a refined target customer, a volume screen and per-questionnaire pricing as the fallback.
- **Consensus:** Majority with reservations. The Product Leader and the Critic voted AGREE WITH RESERVATIONS, and both sets of reservations are now in the decision.
- **Dissent:** The E&O ceiling was USD 6k a year in the Operator's plan; the Critic's USD 4k was adopted. The Product Leader warns that running clients' Vanta modules would place our asset inside a platform.
- **Confidence:** Medium. The ramp of new customers is the hard constraint. At 1 new customer a month, MRR is about USD 13k in December.
- **Open questions:** the founder check itself (not human-approved); actual E&O quotes; real questionnaire volume per firm; whether the contracts allow the cross-client question map.
