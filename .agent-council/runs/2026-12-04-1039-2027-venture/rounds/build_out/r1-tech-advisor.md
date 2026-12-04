**Position:** Week 1 needs no product. The stack is Google Workspace, Claude 5.5 models on Amazon Bedrock, about 500 lines of Python and 1Password, for about USD 105–320/month up to 7 customers. That is inside the Operator's USD 600 cap. Build our own software only where the review logs show repeated work after customer 5. Security is part of what we sell: we answer our own questionnaire before we send the first one.

**1 · Week-1 stack** (prices read 2026-12-04)
- **Google Workspace Business Plus:** USD 22/user/month, annual plan. One Shared Drive per client, plus built-in eSignature for client sign-off.
- **Claude 5.5 on Bedrock:** Sonnet 5.5 at USD 2/10 per million tokens (input/output; cache hits USD 0.10), Opus 5.5 at USD 4/20, Haiku 5.5 at USD 0.10/0.50. Regional endpoints cost 10% more.
- **Python scripts:** openpyxl for Excel, python-docx for Word.
- **1Password Teams Starter Pack:** USD 24.95/month, annual, up to 10 users.
- **YubiKeys:** USD 58 each, one-off.
- **If the founder can't code:** AutoRFP.ai from USD 199/month.

**Estimate:** about USD 9 in tokens per 250-question questionnaire, with the client's answer library cached.

| USD/month | 1 customer | 7 customers | 20 customers |
|---|---|---|---|
| Workspace | 22 | 22 | 44 (2 seats) |
| 1Password | 25 | 25 | 25 |
| Claude tokens (est.) | 36 | 250 | 600 |
| Domain, site, trust page (est.) | 20 | 20 | 20 |
| SOC 2, spread over 12 months (est.) | – | – | ~1,000 |
| **Total** | **~105** | **~320** | **~1,690 (5.6% of revenue)** |

**2 · Pipeline** (A = agent, H = human)
1. **Intake.** A (Haiku) logs format, question count, buyer and due date. H accepts the questionnaire within the weekly intake cap.
2. **Parse.** A converts Excel and Word into one standard format, keeping dropdowns and character limits. PDFs are read directly. For portals, we export to Excel where the portal allows it; otherwise H works inside the portal. If the question count doesn't match the source, it goes to H.
3. **Retrieve.** A handles one client per run, using that client's library and documents (SOC 2 report, policies) and never another client's data.
4. **Draft.** A writes each answer with a citation and a confidence level:
   - Green: an approved library answer that hasn't expired.
   - Amber: built from the client's documents.
   - Red: no source. It becomes a question for the client and is never guessed.

   Opus then checks the whole questionnaire for contradictions.
5. **Review.** H reads every Amber and Red answer and 10% of Green ones, and logs the minutes spent.
6. **Sign-off.** The client's named owner approves each answer and e-signs the final version. We never attest.
7. **Submit.** A writes the answers back into the original file with its formatting. H submits through MFA guest accounts the client delegates to us. Where a portal requires an attestation, the client clicks submit.
8. **Library update.** A proposes new entries and H approves them, recording approver, date, expiry and source. Question fingerprints go to the cross-client map.

**3 · Security posture**
- **Per-client isolation:** a separate Shared Drive, library and 1Password vault for each client (the Critic's point). The contractor gets access client by client.
- **Encryption:** Google encrypts data at rest and in transit. Laptops use full-disk encryption, and temporary files are wiped after each run.
- **MFA:** YubiKeys enforced on our own accounts. Portals only through named guest accounts the client delegates; we never hold client passwords.
- **Model providers:**
  - Bedrock. AWS says it doesn't store prompts or outputs; I saw this only in a search snippet.
  - Or the Anthropic API with zero data retention (ZDR). ZDR has to be requested from Anthropic's sales team and may not be granted to a small account.
  - Client data never goes through the Batch API, Files API or code execution, which are not ZDR-eligible. Nor through Fable or Mythos models, which require 30-day retention.
  - Flagged content can be kept for up to 2 years even under ZDR.
- **DPA and subprocessors:** Google, AWS, 1Password, and Stripe for billing only.
- **Our security pack, by 2027-01-31 (about 2 founder days):**
  - a security overview;
  - our own CAIQ Lite, completed by our pipeline, which doubles as the sales demo;
  - the DPA;
  - a retention rule: client data deleted 30 days after a client leaves;
  - an incident plan;
  - the insurance certificate.
- **SOC 2 Type I:** readiness work from July 2027, report by 2027-10-31. Audit fees run USD 5–20k, and compliance platforms USD 6–15k a year. Bundled offers are reportedly about USD 5–10k, but that is unverified. A pen test only once we have a client-facing app.

**4 · Roadmap**
- **Q1:** scripts and spreadsheets only, no user interface (Product Leader, Critic).
- **Q2, after 5 customers:**
  - an internal review queue with timers;
  - expiry alerts for library answers;
  - detectors for the most common questionnaire templates;
  - a Postgres database for the map.
- **Q3:** client-by-client access roles for the contractor, and SOC 2. A client sign-off portal only if clients ask for it.
- **Q4:** buyer playbooks. Predict a buyer's questionnaire and likely follow-up questions while the deal is still open, and seed new clients' libraries from the map.
- **2028:** RFP security sections and due-diligence requests.

**Why the map is defensible:** it holds buyer questionnaires that aren't public, mapped to standard control IDs, together with which answers buyers accepted or questioned. Drafting tools don't see that outcome data. It becomes useful once at least 85% of new questions match an existing group, which I estimate takes 150–300 questionnaires (Q3–Q4 2027). To be honest, Vanta, Conveyor and SecurityPal see far more questionnaires. The map gives us speed in our niche; it is not a moat. We store question text and control mappings only, never client answers, and contracts must allow even that. This needs legal review; it is not legal advice.

**5 · Milestones and kill signals** (all estimates)

| Milestone | Kill signal |
|---|---|
| By 2027-01-15: pipeline runs end to end on the public CAIQ; review takes 280 min or less | More than 20% of incoming files fail to parse, or more than 40% of volume comes through portals that block guest access or export |
| First pilot: every answer cited or marked Red | Any answer delivered without a citation, or any data crossing between clients: stop intake and disclose |
| Library hit rate at least 80% by each customer's second month | Hit rate below 60% at a customer's third questionnaire, or median below 70% at month 4: switch to per-questionnaire pricing |
| Review at most 3 h per customer per month from month 4 | Review minutes don't fall for 3 months in a row |
| Q3: contractor works alone, with founder rework of 10% or less | Clients change more than 10% of answers at sign-off after month 2 |

**Concerns:**
- The founder's security literacy is still unverified.
- workspace.google.com and docs.aws.amazon.com are blocked in this session, so the Workspace and Bedrock points come from search snippets.
- Some portals forbid submission by third parties.

**Sources (read 2026-12-04):**
- [Claude pricing](https://platform.claude.com/docs/en/about-claude/pricing)
- [Claude data retention](https://platform.claude.com/docs/en/manage-claude/api-and-data-retention)
- [Google Workspace Business editions](https://knowledge.workspace.google.com/admin/getting-started/editions/business-editions) (snippet only)
- [Google eSignature](https://support.google.com/docs/answer/16704506) (snippet only)
- [1Password pricing FAQ](https://support.1password.com/cs/business-pricing-faq/) (snippet only)
- [YubiKey 5 NFC](https://www.yubico.com/us/product/yubikey-5-series/yubikey-5-nfc) (snippet only)
- [Bedrock data protection](https://docs.aws.amazon.com/bedrock/latest/userguide/data-protection.html) (snippet only)
- [Rippling: SOC 2 for startups](https://www.rippling.com/blog/soc-2-for-startups) (snippet only)
- [Bright Defense: SOC 2 cost](https://www.brightdefense.com/resources/soc-2-certification-cost/) (snippet only)
- [Comp AI pricing](https://soc2auditors.org/insights/comp-ai-pricing/) (snippet only; third-party, unverified)
