# Distil Labs track – candidate verticals (top 10)

Goal: each of us takes one or two candidates, explores for 1–1.5h, and then we pick one.
Constraints we agreed on: laptop demo (Ollama, ~1B–3B student model). Side prizes are nice to have, not a deciding factor.

---

## Requirements we check against

| #  | Requirement | Source |
|----|-------------|--------|
| R1 | Task fits a distil labs task type: classification, question answering (also covers extraction and text→text), open-book QA (RAG), closed-book QA, tool calling (**Llama3 student only**) | distil-cli docs |
| R2 | Output is easy to score, so we can show a before/after number (40% of judging is technical execution plus measured improvement) | track brief |
| R3 | We can get 10–50 seeds plus a held-out test set from **synthetic or public data only** | track brief |
| R4 | The base model clearly fails today, so there is room to improve (custom taxonomy, custom rules, German, odd formats) | our eval story |
| R5 | Runs on a laptop at demo speed (≤3B) | our decision |
| R6 | There is a credible reason to run it locally (privacy, offline, cost per item, latency) | track theme "Going Offline" |
| R7 | We can use 4 partner techs. Base set: Gemini (seed generation + cloud comparison), Tavily (public test inputs / lookups), Aikido (last hour). The 4th is ClickHouse, Gradium, or Vonage | hackathon rules |
| R8 | One end-to-end flow we can demo in under 3 minutes | general tips |
| R9 | Not just a copy of distil's own example list (creativity is 30%) | track brief |

---

## Ranking

| Rank | Candidate | Group | Task type | R1–R9 | Verdict |
|---|---|---|---|---|---|
| 1 | S2 Secret-leak redactor for logs | Security | QA (JSON) | 9/9 | Strongest "why local" |
| 2 | L2 Contract playbook checker | Legal | Classification | 9/9 | Domain knowledge we write ourselves |
| 3 | M2 Patient message / call triage | Medical | Classification | 9/9 | Pairs with Gradium voice |
| 4 | S1 Live log threat classifier | Security | Classification | 8/9 | Great live demo; "why not regex?" risk |
| 5 | L1 Court-decision anonymizer (DE) | Legal | QA (JSON) | 8/9 | Close to distil's "PII redactor" example |
| 6 | M1 Doctor's letter → structured JSON (DE) | Medical | QA (JSON) | 8/9 | Base models already decent → smaller gain |
| 7 | S4 IDS/SIEM alert triage | Security | Classification | 7/9 | Overlaps S1; labels feel arbitrary |
| 8 | S3 Plain English → firewall rule | Security | QA | 6/9 | Close to distil's "English → shell" example; hard to score |
| 9 | W1 Machine error log → diagnosis (offline factory) | Wildcard | Open-book QA | 6/9 | Weak public data |
| 10 | W2 Bank transactions → German tax categories | Wildcard | Classification | 7/9 | Safe fallback, low creativity |

---

## Candidates

### 1. S2 – Secret-leak redactor ("nothing leaves the box unredacted")

- **Task:** log/config/chat line → `{"type": none|password|api_key|token|private_key|conn_string|..., "value": "..."}`. Code then masks the value.
- **Example:** `INFO login retry for svc-backup, pw was Winter2026! (temp)` → `{"type":"password","value":"Winter2026!"}`
- **Data:** fully synthetic. Fake keys are easy to generate, and we must **never use real secrets**.
- **Why local:** you cannot send secrets to a cloud LLM in order to find them. This is the clearest local story of all 10.
- **Eval:** precision/recall per type vs. base model **and** vs. gitleaks/trufflehog (regex + entropy). Our edge: contextual secrets in free text ("pw was …", "the password is hunter2") that regex tools miss.
- **4th partner:** ClickHouse (store only redacted logs) or Vonage (2FA to reveal the original).
- **Fact-check:** ✅ all 9. ⚠️ Pick test cases where gitleaks loses. It wins on plain high-entropy keys.

### 2. L2 – Contract playbook checker

- **Task:** contract clause → `standard | acceptable_deviation | escalate | missing`, scored against a company playbook **we write** (liability cap, governing law, notice period, auto-renewal, IP, …).
- **Data:** CUAD (510 public commercial contracts, 41 clause categories, CC BY 4.0) gives the clause text. Labels come from our playbook, using Gemini as teacher.
- **Why local:** client confidentiality and lawyers' professional secrecy (§203 StGB); contracts under NDA.
- **Eval:** label accuracy. The playbook isn't in any base model, so we can expect a large gain. This matches the brainstorm point "domain-specific knowledge / company policies".
- **Demo:** drop in an NDA and get a traffic-light review per clause. Tavily looks up background on escalated clauses.
- **Fact-check:** ✅ all 9. ⚠️ Stay at clause level; don't feed whole contracts to a 1B model.

### 3. M2 – Patient message / phone triage for a doctor's practice

- **Task:** message or transcribed call → `emergency_112 | same_day | routine_appt | prescription_refill | sick_note_admin | other`.
- **Data:** synthetic (Gemini) plus triage rules we write (e.g. chest pain + sweating → 112).
- **Why local:** health data (GDPR Art. 9); a practice has no IT department or cloud contracts.
- **Eval:** accuracy plus **recall on emergencies**, the metric that matters.
- **4th partner:** Gradium, where the patient calls and the agent answers and routes. Strong demo and also the side prize.
- **Fact-check:** ✅ all 9. ⚠️ Frame it as routing, not diagnosis. Avoid medical claims.

### 4. S1 – Live log threat classifier

- **Task:** auth.log / nginx / syslog line → `benign | brute_force | cred_stuffing | priv_esc | recon_scan | web_attack | c2_beacon`.
- **Data:** Loghub (public OpenSSH/Linux/Apache logs, mostly unlabeled) plus synthetic attack lines.
- **Why local:** log volume makes a cloud call per line too expensive and slow, logs contain IPs, users and internal hosts, and it works air-gapped.
- **Demo:** run hydra/curl attacks against a local container and watch a ClickHouse dashboard light up.
- **Fact-check:** ✅ R1–R8. ⚠️ R9/R4: fail2ban-style regex is a strong baseline. Test on obfuscated or novel variants and show the regex comparison too.

### 5. L1 – German court-decision anonymizer

- **Task:** sentence → JSON list of entities to replace (persons, addresses, companies, case numbers), following court anonymization rules (e.g. judges and authorities stay).
- **Data:** German Legal NER dataset (Leitner et al. 2019, court decisions, 19 entity classes, public). Second trick: take already-anonymized public decisions and put fake names back in to get training pairs.
- **Why local:** unpublished decisions contain personal data. Usefulness: only a small fraction of German decisions are ever published, and manual anonymization is a key bottleneck.
- **Eval:** entity F1 plus a "leak rate" (entities that slipped through).
- **Fact-check:** ✅ R1–R8. ⚠️ R9: close to distil's "PII redactor" example, so lead with the court-specific rules.

### 6. M1 – Doctor's letter / clinical note → structured JSON (German)

- **Task:** note → `{diagnoses[], meds[{name, dose, schedule}], allergies[], follow_up}`.
- **Data:** MTSamples (public transcribed reports, English) and Synthea (synthetic patients), plus synthetic German letters.
- **Why local:** patient data, GDPR Art. 9, §203 StGB.
- **Eval:** field-level F1 with **our own scorer**. Don't rely only on distil's default LLM judge.
- **4th partner:** Gradium (the doctor dictates and the form fills).
- **Fact-check:** ✅ R1–R3, R5–R9. ⚠️ R4: base models already extract reasonably well. Get the gain from a strict schema, German, and abbreviations ("1-0-1", "b.B.", "Z.n.").

### 7. S4 – IDS/SIEM alert triage

- **Task:** Suricata/Wazuh alert JSON → severity P1–P4 + likely false positive + next action.
- **Why local:** SOC data is sensitive, and alert volume is high.
- **Fact-check:** ⚠️ The labels come from a policy we invent, which the jury may find arbitrary. ⚠️ Overlaps S1, so explore only one of S1/S4.

### 8. S3 – Plain English → firewall rule (nftables/ufw)

- **Task:** "block SSH from outside 10/8 except the bastion" → nft rule. Use QA; tool calling would force a Llama3 student.
- **Eval:** `nft -c` syntax check plus exact match. Semantic equivalence is hard to score.
- **Fact-check:** ⚠️ R2 hard, ⚠️ R9 close to distil's "English → shell commands", ⚠️ not really "real-time data".

### 9. W1 – Machine error log → diagnosis + action (offline factory)

- **Task:** proprietary error code/log + manual excerpt → cause + fix (open-book QA).
- **Why local:** OT networks on the shop floor are air-gapped, which is very strong.
- **Fact-check:** ❌ R3: there are few public machine manuals, and a made-up machine is less convincing. New domain for us.

### 10. W2 – Bank transactions → German tax categories (EÜR) for freelancers

- **Task:** transaction text → tax category. Easy to score, synthetic data, financial privacy.
- **Fact-check:** ⚠️ R9: it's on distil's own example list ("bank transaction categorizer"). Keep as a fallback only.

---

## Suggested split for the 1–1.5h exploration

- **Security person:** S2 (+ S1 as an alternative)
- **Legal person:** L2 (+ L1)
- **Medical person:** M2 (+ M1)

Quick checks worth doing during exploration (free-form, but these decide the pick):

1. Can I write 5 real-looking seed examples in 15 minutes?
2. Run 10 of them through `ollama run llama3.2:1b`. Does it clearly fail? If the base model already does well, drop the candidate.
3. Can I state the demo in one sentence, and the "why local" reason in one sentence?
4. Where do 40 held-out test examples come from?

---

## Corrections / additions to `docs/big-berlin-hack-research.md`

- distil labs has **5 task types**: classification, question answering, open-book QA (RAG), closed-book QA, tool calling. "Extraction" is not separate; it falls under question answering.
- **Tool calling only works with Llama3-family students.** Avoid it unless we want Llama.
- The default eval for QA/classification is **LLM-as-a-judge**. For a credible before/after table, add our own exact-match or F1 scorer.
- Deployment: the downloaded model package includes an Ollama Modelfile (vLLM and a Python client are alternatives), so a laptop works. GGUF export is not explicitly confirmed.
- The suggested default student is Llama-3.2-1B-Instruct. The research doc's "350M / 4B" sizes are unverified for this event.
- Still open: does distil labs count as one of the 4 partner techs? Ask on Discord.
- These facts come from secondhand summaries of the distil-cli docs (DeepWiki). Re-check against `hackathon.md` on site.

Sources:

- https://deepwiki.com/distil-labs/distil-cli-skill/4-task-types
- https://deepwiki.com/distil-labs/distil-cli-skill/4.3-tool-calling
- https://deepwiki.com/distil-labs/distil-cli-skill/5-data-preparation-guide
- https://deepwiki.com/distil-labs/distil-cli-skill/9.2-ollama-deployment
