**Position:** Model tokens are a small part of what these jobs cost to deliver. Across three back-office jobs they are 3–12% of unit cost, so if model prices double, unit cost rises by at most about 12%. Paid review minutes are the main cost. That means the Operator's cap of AI costs at 15% of revenue is easy to meet. The Product Leader's limit of 3 founder hours per customer per month is the one that will bind. On the legal side, all three jobs stay outside the EU high-risk rules as long as we never make decisions about individuals. AR follow-up carries the most US legal risk. This is not legal advice.

**Q5 · Cost per customer per month (my estimates)**

Assumptions:
- **Models:** list prices in USD per million tokens, input/output: Haiku 5.5 $0.10/$0.50, Sonnet 5.5 $2/$10 (cache reads $0.10), Opus 5.5 $4/$20 ([pricing](https://platform.claude.com/docs/en/about-claude/pricing), read 2026-12-04). Token counts assume the newer tokenizer, which produces about 30% more tokens.
- **Retries:** a multiplier of ×2, or ×1.5 for questionnaires, covers retries.
- **Review:** costed at $50/h, my assumed rate for a contractor.
- **Tools:** n8n Pro costs about €60/month for 10,000 workflow runs ([collab365](https://spaces.collab365.com/posts/n8n-keeps-cloud-prices-flat-and-adds-more-ai-build-Xuioxz), Jul 2026, search snippet only). Adding email and hosting, I estimate $15–20 per customer, with the stack shared across 10 customers.

| Job (assumed volume) | Token arithmetic | Tokens | Tools | Review | **Total** | At 2× prices |
|---|---|---|---|---|---|---|
| A. AR follow-up (60 open invoices, 180 reminder drafts) | Sonnet: 180 × (2k new + 4k cached input, 400 output) = $0.0084 each = $1.51. Haiku: triage 60 replies = $0.02. Opus: 4 weekly summaries (30k in / 3k out) = $0.72. Sum ×2 | $4.50 | $15 | 50 min, $42 | **~$61** | ~$66 |
| B. Vendor security questionnaires (4 per month × 250 questions) | Sonnet: 250 × (8k in / 300 out) = 250 × $0.019 = $4.75. Opus consistency pass (150k / 20k) = $1.00. Per questionnaire $5.75, × 4, then ×1.5 | $35 | $15 | 280 min, $233 | **~$283** | ~$318 |
| C. Bookkeeping prep (400 transactions, 3 accounts) | Haiku: categorise 400 × $0.00025 = $0.10. Sonnet: 60 escalations × $0.013 = $0.78. Opus: 3 reconciliations (80k / 8k) = $1.44. Documents and memo about $1. Sum ×2 | $7 | $20 | 90 min, $75 | **~$102** | ~$109 |

Job B breaks the 3-hour limit until an approved answer library covers about 80% of questions. After that, review falls to about 100 minutes ($83) a month.

**Q6 · Rules in force, December 2026**
- **EU AI Act:**
  - The amending Regulation (EU) 2026/1744 has been in force since 27 Jul 2026 ([Cuatrecasas](https://www.cuatrecasas.com/en/global/intellectual-property/art/digital-omnibus-ai-has-been-published), snippet). It moves the Annex III high-risk duties to 2 Dec 2027 and the Annex I duties to 2 Aug 2028.
  - My reading: these jobs fall under Annex III only if we assess the creditworthiness of individuals.
  - What applies now: the Art. 50 transparency duties, in force since 2 Aug 2026, and the Art. 4 AI-literacy duty, which has been softened to "take measures" ([KI-Campus](https://ki-campus.org/en/blog/eu-ai-act-ai-omnibus-recalibrates-article-4-ai-literacy-remains-mandatory), snippet).
- **US federal:** the executive order of 11 Dec 2025 sets up a Justice Department task force to challenge state AI laws, but it strikes none of them down ([King & Spalding](https://www.kslaw.com/insights/articles/new-state-ai-laws-are-effective-on-january-1-2026-but-a-new-executive-order-signals-disruption), Dec 2025).
- **US states:**
  - **Colorado:** SB 26-189 replaces the 2024 Act from 1 Jan 2027. It covers decisions made with automated decision-making technology (ADMT). Enforcement is reportedly stayed while the xAI lawsuit is pending ([DWT](https://www.dwt.com/blogs/privacy--security-law-blog/2026/05/colorado-ai-act-repeal-new-transparency-law), May 2026).
  - **California:** the privacy regulator's (CPPA) ADMT notices are due by 1 Jan 2027 for "significant decisions", which include decisions about financial services ([Paul Hastings](https://www.paulhastings.com/thought-leadership/long-awaited-ccpa-regulations-take-major-step-toward-effectiveness)).
- **Collections law:**
  - The federal FDCPA does not cover commercial debt.
  - California's Rosenthal Act has covered commercial debt up to $500k owed or guaranteed by individuals since 1 Jul 2025 ([Mayer Brown](https://www.mayerbrown.com/en/insights/publications/2025/06/reminder-californias-new-commercial-debt-collection-protections-take-effect-july-1-2025), 30 Jun 2025).
  - [Arkansas](https://labor.arkansas.gov/licensing/arkansas-state-board-of-collection-agencies/faqs-for-collection-agencies/) and [Tennessee](https://support.commerce.tn.gov/hc/en-us/articles/46330582777747-FAQs) require a licence even for business-to-business collectors.
  - So we send reminders in the client's own name, as their own accounts-receivable follow-up, and never act as a third-party collector.
- **Data protection:**
  - Under GDPR we are a processor, so we need a data processing agreement under Art. 28, a list of our subprocessors and a legal basis for transfers outside the EU.
  - Connect to clients' accounting systems with read-only access.
  - SOC 2: the only evidence I found on what SMB buyers expect comes from vendors who sell SOC 2 tooling. Start with a security pack, and get a SOC 2 Type I report when a deal needs it.
- **Model provider terms:**
  - **Anthropic Commercial Terms** ([page](https://www.anthropic.com/legal/commercial-terms) shows effective 17 Jun 2025; read 2026-12-04):
    - §A.1 allows using the service "to power products and services Customer makes available to its own customers".
    - The customer owns the outputs.
    - Reselling the service needs Anthropic's approval (§D.4).
  - **Anthropic usage policy** ([AUP](https://www.anthropic.com/legal/aup), effective 12 Nov 2026):
    - Finance and credit are high-risk areas. Recommendations about specific people need review by a qualified person and disclosure that AI was used.
    - Internal drafting and general business operations are excluded.
    - Agents that write directly to external people must disclose that they are AI.
  - **OpenAI Services Agreement** (1 Jan 2026; seen as a search snippet only): end users may receive output, OpenAI assigns its rights in output to the customer, and reselling account access is banned.
  - **Verdict:** we may sell a service whose output our agents produce. We may not resell API access.

**Q8 · Which jobs agents can do reliably, and which need judgment**
- **Ready for agents** (the output can be checked against something outside the model):
  - categorising transactions to a fixed chart of accounts;
  - matching bank lines and payments (the reconciliation must tie to zero);
  - pulling data from invoices and receipts (totals check the result);
  - drafting payment reminders from the receivables aging report;
  - drafting questionnaire answers from an approved library, citing the source answer.
- **Still needs heavy human judgment:**
  - **Month-end close over several months:** in Penrose's AccountingBench, Claude 4's accuracy fell from above 95% to below 85% as errors piled up ([Gigazine](https://www.gigazine.net/news/20250724-accountingbench/), 24 Jul 2025).
  - Accruals and revenue recognition.
  - Billing disputes and payment plans.
  - Signing off that security controls exist, because a wrong "yes" is a misrepresentation.
  - Setting credit terms for individuals.
  - Even the best model scored only 77–79% on DualEntry's 101 accounting tasks and was weakest on reconciliation and close ([IT Brief](https://itbrief.co.uk/story/gpt-5-4-tops-ai-accounting-test-but-errors-remain-high), Mar 2026, snippet).

**Concerns:**
- The accounting benchmarks are run by vendors (DualEntry sells accounting software), so the Critic should weight them accordingly.
- These sites were blocked in this session, so for them I saw only search snippets: fpf.org, whitecase.com, openai.com, cfo.com, dualentry.com and arxiv.org.
- I have not verified the status of the stay on Colorado enforcement.
- A lawyer should check collection-licensing rules before we launch an AR service.
