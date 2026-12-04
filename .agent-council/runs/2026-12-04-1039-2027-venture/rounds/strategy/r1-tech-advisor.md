**Position:** I would build the vendor security questionnaire service and design its answer engine so it can take on RFP security and compliance sections later. It needs no system integration: documents go in, a completed spreadsheet or portal comes out. Every answer can be checked against a cited document, and it is the only one of the four niches whose asset grows across clients. AR follow-up and bookkeeping prep are the quickest to set up, but their data and learning sit inside QuickBooks and Xero, which are already shipping the same agents. This is not legal advice.

**Arguments: ranked on feasibility plus defensibility**

| # | Niche | Set up in under 2 weeks? Tools | Asset that builds up | Access hurdles | Absorption risk in 2027 |
|---|---|---|---|---|---|
| 1 | Security questionnaires | About 1 week: a Drive folder per client under NDA, Sonnet 5.5 retrieval with citations, an Airtable answer library (answer, evidence, approver, expiry date), a spreadsheet filler, 1Password for portal guest logins | Client-approved answers with their sources; a cross-client map of buyer questionnaires that keep recurring, and which answers trigger follow-up questions | The client must share its SOC 2 report and pen test under NDA; buyer portals need guest invites; we will have to answer the client's security questionnaire ourselves (DPA, subprocessors, MFA) | High for software, medium for a done-for-you service |
| 2 | RFP drafting | About 1 week: Drive, Claude, Word templates, the free SAM.gov API | A library of past-performance write-ups and résumés; cross-client win/loss and debrief data | Controlled government information (CUI) in attachments still falls under the DFARS 7012 rule, even though CMMC Phase 2 was suspended on 13 Jul 2026; bid deadlines pile up on a single reviewer | Medium |
| 3 | Bookkeeping prep | About 1 week: an accountant-user seat in QBO or Xero, plus Dext or Hubdoc | Categorisation rules, but these live in the ledger | Access is easy; errors compound in a close that runs over several months | High |
| 4 | AR follow-up | A few days, but sending from the client's domain needs mailbox delegation, which triggers an IT review | Each debtor's payment history, which is already in the ledger | Collection licences; email deliverability | Very high |

- **The model vendors** can draft answers from a PDF. They don't hold the client's sign-off, the source behind each answer, the portal work or the accountability for a wrong "yes". That is the opening.
- **The Researcher's Intuit point** rules out niches 3 and 4 as a route to software. Double already sells AI bookkeeping to firms, and Xero's JAX assistant now runs payment follow-ups.
- **The Critic's "mirage PMF" test** (revenue that looks like software but margins of a staffing firm) is easiest to pass here. In my Research estimate, review time per client falls from about 280 to about 100 minutes a month once the library covers 80% of questions. Make the library's hit rate the leverage measure. Use a tool such as AutoRFP.ai or Conveyor's free tier, and build our own software only after 5 clients.

**Evidence / basis** (all from search snippets, read 2026-12-04; vanta.com and conveyor.com are blocked in this session, so I could not open them):
- **Vanta:** AI questionnaire automation is capped at 25 a year on Plus and 144 on Professional (vanta.com/pricing). An AWS Marketplace listing prices the module at USD 10,000 for 144 a year (aws.amazon.com/marketplace/pp/prodview-5ophamrbfxt44).
- **Drata:** AI Questionnaire Assistance covers up to 100 questionnaires (drata.com/pricing).
- **Conveyor:** free tier; Business plan from USD 9,600 a year (conveyor.com/pricing, as of Jul 2026).
- **SecurityPal:** reportedly starts around USD 10k a year (auditxyz, unverified). Its concierge teams are sized for about 250 questionnaires (cybersectools.com).
- **RFP tools:** AutoRFP.ai from USD 199/month (Capterra).
- **Bookkeeping and AR tools:** Double charges USD 10/25/50 per client per month (g2.com/products/double-double/pricing). Xero announced JAX payment follow-ups in Jul 2026 (itbrief.com.au). Chaser starts at USD 259/month (softwareadvice.com).
- **CMMC suspension:** dodcio.defense.gov/cmmc/About.
- **API fees:** Xero moved to tiered developer fees on 2 Mar 2026 (developer.xero.com/pricing). Intuit's per-call API fees took full effect on 1 Nov 2025 per a third-party report (apideck.com); Intuit's own FAQ confirms the tier credits and overage charges (developer.intuit.com). Both raise the cost of any software built on the QuickBooks or Xero ledger.

**Concerns**
- Many target buyers already pay Vanta or Drata, which include 25–144 questionnaires a year. The pitch has to be "answered for you, not just drafted", and we should read from their trust centres rather than compete with them.
- A wrong attestation is a misrepresentation. The client must approve every answer, and we need errors-and-omissions insurance.
- Answer libraries are easy to export, so lock-in for any single client is weak. The real moat is the cross-client map of buyer questionnaires plus how fast we can review.
