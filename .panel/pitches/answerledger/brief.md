# Market brief: AnswerLedger

> Research status: VERIFIED: web research, 19 sourced facts

## Summary

Vendor security questionnaire response is a crowded and consolidating category. Compliance platforms are bundling AI answering (Vanta launched its Customer Trust Agent in March 2026, Drata bought SafeBase for USD 250M, SecurityScorecard bought HyperComply), and venture-backed SecurityPal already sells a human-plus-AI done-for-you service at custom enterprise-style prices. The strongest signal in favour is that the pain is widely documented: small firms without a security team describe questionnaires as 15-40 hour jobs, and both freelancers and fractional CISOs sell this work ad hoc, which shows people pay for it. The strongest signal against is that incumbents are moving from drafting answers towards end-to-end handling, and most of Vanta's agent features were still 'coming months' at launch, so the gap a service fills may narrow within the founder's first year. Notable gaps: no independent data on how many questionnaires a 10-150 person SaaS firm receives each month (the key demand assumption D11), no reliable count of SOC 2-holding small SaaS firms, and no shutdowns found in the category. All page fetches failed (vanta.com, conveyor.com and helpnetsecurity.com could not be reached from this session), so every fact below rests on search-result snippets and was not read in full.

## Market size

**$150M** — Annual serviceable spend on done-for-you security questionnaire completion by B2B SaaS firms with 10-150 staff that sell to enterprises, worldwide (mostly US).
Method: Bottom-up and low confidence. About 30,800-35,000 SaaS companies worldwide (aggregator estimates, B17). Assume roughly 25-30% are in the 10-150 staff band, sell upmarket and get regular questionnaires, which gives about 8,000-10,000 firms. Multiply by the pitch's USD 18,000/yr retainer to get about USD 145-180M, rounded to USD 150M. That is a ceiling on willingness to pay at this price, not prove…
Confidence: low

## Competitors

| Name | What | Pricing | Funding | Threat |
|---|---|---|---|---|
| Vanta (Questionnaire Automation + Customer Trust Agent) | Compliance automation platform. AI drafts questionnaire answers from a knowledge base. The March 2026 agent adds intake through the Trust Center, routing to owners and a self-improving knowledge base; the rest of the features were promised… | Add-on; per dossier D1, capped at 25/yr (Plus) or 144/yr (Professional), about USD 10k for 144/yr on AWS Marketplace | Large venture-backed (figures not verified in this brief) | high |
| Drata (with SafeBase) | Compliance automation plus SafeBase trust centre, acquired in 2025. SafeBase had earlier bought Stacksi for AI questionnaire automation. | Not public; dossier says up to 100 questionnaires on some tiers | Acquired SafeBase for USD 250M (Feb 2025) | high |
| SecurityPal | Done-for-you questionnaire completion: AI plus a human analyst team based in Nepal. Also sells vCISO services. The closest direct substitute. | No public list price; custom quote driven by volume; third-party estimate of about USD 10k/yr | USD 21M from stealth (CB Insights: 2 rounds, Series A Sep 2022); a larger figure is reported but unconfirmed | high |
| Conveyor | Standalone LLM-based questionnaire and RFP automation with a trust centre | Free tier; Business from about USD 9,600/yr including 20 questionnaire credits (per G2 snippet) | USD 12.5M raised Oct 2023 | high |
| HyperComply (SecurityScorecard) | AI questionnaire platform (RespondAI) with human verification, now part of a security ratings company | Not public | Acquired by SecurityScorecard, Sep 2025 (price undisclosed) | medium |
| RFP response tools (Inventive AI, Loopio, Responsive) | General RFP/answer-library software that also handles security questionnaires; built for sales and proposal teams | Inventive about USD 830/mo; Responsive from about USD 80-299/user/mo; Loopio quote-based (third-party estimates) | Various; not checked | low |
| Freelancers and fractional CISOs | Per-questionnaire gigs on Fiverr and Upwork, and fractional CISO retainers that include questionnaire work | Fractional CISO for startups about USD 1,500-5,000/mo; USD 200-400/h; freelancer per-questionnaire packages | n/a | medium |
| Do nothing: CTO plus spreadsheet, standard forms, or a trust centre | The CTO or a senior engineer answers by hand from a reused answer spreadsheet, or pushes buyers to standard forms (CAIQ, VSA, Google VSQ) or a public trust page | Free in cash; costs engineer hours | n/a | high |

## Facts (cite these ids)

| ID | Grade | Claim | Source |
|---|---|---|---|
| B1 | 2 | Vanta announced new agents, including a Customer Trust Agent for inbound security questionnaires, on 19 March 2026. Per Vanta, only the self-improving knowledge base was usable at launch (for Questionnaire Automation customers); the remaining Customer Trust Agent features were to follow in 'the coming months'. | https://www.businesswire.com/news/home/20260319211415/en |
| B2 | 2 | A Vanta community product update says the Vanta Agent can answer questions from pasted questionnaires using the knowledge base and previous responses, but only for Questionnaire Automation customers on certain tiers. | https://community.vanta.com/x/vanta-product-updates/msg_8y62Tluf2NdD/vanta-agent-enhancements-smarter-answers-for-quest |
| B3 | 3 | Drata acquired SafeBase, a security review and trust centre startup, for USD 250M in February 2025. | https://techcrunch.com/2025/02/12/security-compliance-firm-drata-acquires-safebase-for-250m |
| B4 | 2 | SecurityScorecard acquired HyperComply, an AI questionnaire platform whose RespondAI output is backed by human verification, in September 2025. The price was not disclosed. | https://www.businesswire.com/news/home/20250915239121/en |
| B5 | 2 | SafeBase announced it was acquiring Stacksi, an AI-powered security questionnaire automation platform (date not shown in the search snippet). | https://www.helpnetsecurity.com/?p=275267 |
| B6 | 3 | Conveyor raised USD 12.5M in October 2023 to automate security reviews with large language models. | https://techcrunch.com/2023/10/11/conveyor-raises-12-5m-to-automate-security-reviews-using-llms |
| B7 | 2 | Per G2's pricing listing, Conveyor has a free plan and a paid tier from about USD 9,600/yr that includes unlimited seats and 20 questionnaire credits. Tier names differ across sources. | https://g2.com/products/conveyor-conveyor/pricing |
| B8 | 2 | SecurityPal came out of stealth with USD 21M in funding, selling security questionnaire completion as a service. | https://prnewswire.com/news-releases/securitypal-emerges-from-stealth-with-21m-to-end-the-dreaded-security-review-301627541.html |
| B9 | 3 | VentureBeat reported that SecurityPal combines AI with a team of experts in Nepal to speed up enterprise security questionnaires; the 87x speed figure is the company's claim. | https://venturebeat.com/ai/securitypal-combines-ai-and-experts-in-nepal-to-speed-enterprise-security-questionnaires-by-87x-or-more |
| B10 | 2 | Vendr reports that SecurityPal does not publish standard list pricing; buyers get custom quotes after a discovery call, and questionnaire volume is the main price driver. | https://www.vendr.com/marketplace/securitypal |
| B11 | 2 | SecurityPal also markets vCISO services, which overlap with the fractional-CISO referral partners the pitch plans to recruit. | https://www.securitypalhq.com/services/vciso |
| B12 | 1 | MentorCruise says startups typically pay USD 1,500-5,000/month for fractional CISO engagements (broader market USD 4,500-12,500), and hourly work runs USD 200-400. | https://mentorcruise.com/fractional-ciso/ |
| B13 | 1 | A security services blog claims a master answer library cuts questionnaire completion from about 40 hours to 4-6 hours. | https://petronellatech.com/blog/vendor-security-questionnaire-guide-how-to-answer-without-a-security-team |
| B14 | 1 | An Indie Hackers post titled 'Why is filling out a SIG security questionnaire still a 15-hour job in 2026' shows founder-level pain; it is a single anecdote. | https://www.indiehackers.com/post/why-is-filling-out-a-sig-security-questionnaire-still-a-15-hour-job-in-2026-5824d125ab |
| B15 | 1 | Freelancers on Fiverr sell vendor security questionnaire help as packages covering a single questionnaire, with custom quotes for more. | https://fiverr.com/ggassoc/assist-with-your-vendor-security-questionnaires |
| B16 | 1 | ComplyJet's 2026 market analysis states that nobody knows how many companies actually hold a SOC 2 report. | https://www.complyjet.com/blog/soc-2-compliance-market-size |
| B17 | 1 | Aggregator estimates put SaaS companies at about 30,800-35,000 worldwide and about 17,000-19,000 in the US; the methodology is unclear. | https://www.zippia.com/advice/saas-industry-statistics/ |
| B18 | 1 | A practitioner essay recommends pushing back on or standardising 'dumb security questionnaires', a do-nothing substitute that lowers the need to answer bespoke forms. | https://ramimac.me/dsqs |
| B19 | 1 | A competitor's blog lists Inventive AI at about USD 830/month billed annually with unlimited users, a lower price point for AI drafting software than the pitch's USD 1,500/month service. | https://www.inventive.ai/blog-posts/loopio-pricing |

## Risks the analyst sees

- Platform bundling: Vanta, Drata and Conveyor are adding agentic, end-to-end questionnaire handling (B1, B2, B3), so the 'someone still has to check and submit' gap may shrink during 2027.
- A funded direct competitor (SecurityPal, B8-B10) already sells done-for-you completion with an offshore analyst team, likely at a lower cost to serve.
- Unverified volume: no third-party data shows that 10-150 staff SaaS firms get 2 or more questionnaires a month. If volume is lumpy, a USD 1,500/month retainer will feel expensive and churn after the first term.
- Liability: drafting a wrong 'yes' that a client signs could still trigger claims or reputational damage despite the 'we never attest' stance. E&O cover cost and availability are unconfirmed.
- Data handling: clients' SOC 2 reports and policies are often under NDA. Buyer portals may forbid third-party or delegated access, and storing question text across clients may conflict with client contracts.
- Channel conflict: fractional CISOs (B12) and SecurityPal's vCISO arm (B11) sell overlapping work, so referral partners may treat the service as a competitor rather than a source of leads.
- Single-founder capacity: review time per customer drives margins, and founder security literacy is unverified, so quality and throughput depend on one person.
- Price anchoring: AI drafting software costs USD 0-830/month (B7, B19) and freelancers sell single questionnaires, which squeezes a retainer priced at USD 18k/yr plus setup.
