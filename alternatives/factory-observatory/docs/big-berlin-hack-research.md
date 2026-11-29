# Big Berlin Hack – Research Notes

Source: hackathon dashboard (hackathons.techeurope.io), Competition / Partners / FAQ tabs, read 26 Nov 2026.
Briefs are marked "subject to change" in places — re-check on the day.

---

## 1. Basics

- When: Sat 28 Nov 2026, 10:00 – Sun 29 Nov 2026, 19:00 (CET)
- Where: CODE University / The Delta Campus, Berlin
- Hosts: {Tech: Europe} x CODE University x The Delta Campus
- Team size: solo or up to 5. Matchmaking right after the opening.
- Venue open all night; naps on couches OK, no full-night sleeping.
- Food: lunch + dinner free, snacks and drinks all the time.
- Help/announcements: the platform + Discord (each partner has a channel, e.g. #distil-labs).

### Schedule
Sat 28 Nov
- 10:00 Doors open & networking
- 10:45 Opening & matchmaking
- 13:00 Lunch
- 16:00 Chess tournament (side event)
- 18:00 Espresso martinis & mulled wine
- 19:00 Pizza

Sun 29 Nov
- 14:00 SUBMISSION DEADLINE (competition opt-in) & lunch
- 15:30 Live demos
- 16:30 Award ceremony

Realistic build time: ~26 hours.

---

## 2. Rules & submission

Requirements
- Submit by Sun 14:00
- Max 5 people per team
- Use at least 4 partner technologies (listed under "Resources")
- Project newly created at the hackathon (boilerplates allowed)

What to submit
- 2-minute video demo (Loom or similar): explanation + live walkthrough of key features
- Public GitHub repo: full source, README with setup/installation, documentation of all APIs/frameworks/tools used, enough technical docs for the jury

Competition mode
- Stage 1 (pre-selection): judged on creativity & technical complexity, bonus for partner tech.
  8 finalists = 7 track winners + 1 Open Innovation winner.
- Stage 2 (finalists): 5-minute live presentation each; jury picks top 3.

Finalist prizes
- 1st: EUR 10,000 + Google DeepMind credits
- 2nd / 3rd: DeepMind credits

=> Winning a track is the way into the final.

---

## 3. Tracks

### Open Innovation
Build anything using partner tech. 1 finalist spot.

### Almedia – "Run Freecash for a Night"  (prize: Ray-Ban Meta AI glasses)
- Build a decision service connected to a live simulated marketplace: for each arriving
  player, return which game offers to show and the reward for each, within 50 ms.
- Runs Sat afternoon -> Sun 14:00, sped-up time. Live market events (budgets run out,
  games go viral, payouts drop 40%). Delayed, mostly missing feedback. Teams share one market.
- Provided: API docs, sandbox simulator, random baseline on leaderboard, live leaderboard, engineers on site.
- Judging: 60% final profit (penalty for players who leave), 25% engineering (20h reliability,
  adaptation), 15% write-up.
- Note: someone must keep the service up overnight.

### Arbio – "From Guest Problem to Fixed"  (prize: PlayStation 5 per person, max 4, or cash equivalent)
- Short-term furnished rentals. Pick 1–3 layers:
  1. Solve guest problems end to end without a person (voice/chat).
  2. Live assistant for the human agent (suggests replies, looks things up).
  3. Self-updating ticketing system with clear ownership.
- Hard part: the "what to do" knowledge (playbook/ontology) isn't in the data — you build it.
- Provided: mock unit + reservation data, example cases, mentors on site.
- Judging: technical complexity, UX (weighted heavily), creativity, "would we use it Monday".

### Cortea – fraud investigation  (prize: dinner with founders & engineers)
- Interactive tool for an auditor: identify who is committing fraud and severity, prove it with
  evidence, and request as few document samples as possible (sample-request API).
- Wrong accusations count against you.
- Provided (planned): synthetic transactions, company records, documents via API, support.
- Judging: 40% detection/severity/evidence, 25% sampling efficiency, 20% tool & presentation,
  15% creativity/wow.

### Distil Labs – "Going Offline"  (prize: EUR 2,500)  -> see section 5
Fine-tune a small model with distil labs, run it locally, show it beats the base model.

### Qontext – "Brand as Software"  (prize: 2 g gold per member + art tour & dinner)
- Platform that turns a company's brand into a living system agents use:
  brand home (assets + guidance), agent-driven onboarding, delivery to agents (MCP/API/skills)
  with output checks. Show at least one concrete use case.
- Judging: 30% technical, 30% creativity/wow, 20% relevance, 20% taste, 10% vibes.

### Reonic  (prize: EUR 2,500) — no brief published yet
### F13     (prize: EUR 2,500) — no brief published yet
=> Check Discord before Saturday.

---

## 4. Partner technologies (need at least 4)

Official list is under "Resources", which unlocks after check-in at the venue.
Technology partners currently listed:

| Partner         | What it is                                  | Side challenge / prize                           |
|-----------------|---------------------------------------------|--------------------------------------------------|
| Google DeepMind | Gemini models                               | none                                             |
| Tavily          | Web search / extraction / crawling API      | Best use of Tavily (prize not listed)            |
| Gradium         | Real-time voice API                         | EUR 500 + 1M credits + startup program fast-track|
| ClickHouse      | Real-time analytics database                | EUR 500 Amazon voucher + $1,000 credits          |
| Aikido          | Security scanning                           | EUR 1,000 "Most Secure Build"                    |
| Vonage          | Comms APIs (SMS, verify, 2FA)               | Divoom pixel speaker + $100 credits              |

Side challenge details
- Aikido: submit a screenshot of the final Aikido security report (number + categories of
  remaining vulnerabilities). Most secure build wins. Very low effort — do it in the last hour.
- Gradium: integrate the realtime voice API (voice agent, character voice, app that talks back).
  Any track can enter. Claim 100k credits via the Gradium Discord.
- Vonage: working 2FA flow — trigger, OTP delivery via Vonage, verification, grant/deny.

OPEN QUESTION: do track partners (e.g. Distil Labs) count toward the 4? Ask on Discord.

Cheapest set of 4: Gemini + Tavily + Aikido + one of Gradium / ClickHouse / Vonage.

---

## 5. Distil Labs track in depth

Do we get training data?
Yes — but little is needed. Starter datasets are provided for teams without their own data,
and the platform generates most training data itself: you give a task description + 10–50 seed
examples, a large teacher model generates synthetic data, it gets filtered, then a small
student model is fine-tuned.

Steps
1. Pick ONE narrow task (classify, label, extract, convert to commands — not open chat).
2. Define input, exact output format, and a held-out test set (never trained on).
3. Write 10–50 seed examples, upload with the task description.
4. distil labs trains the model.
5. Download and run locally (laptop/phone); build the app around it.
6. Show improvement vs. the untrained base model on held-out examples (bonus: vs. a big cloud LLM).

Their example ideas
- Inbox sorter, voice commands for laptop, PII redactor for documents, bank transaction
  categorizer, field notes -> structured reports offline, action items from transcripts,
  scam message filter on phone, plain English -> shell commands.

Model size
- ~350M: classification, can run on a phone.
- ~4B: voice / longer outputs, slow on most laptops -> can host on distil labs during the hack.

Training time
- Can take hours (third-party summary: "within eight hours"). Start the first run early Saturday;
  expect 1–2 runs, not 5.

Provided
- $200 credits on signup, no card (top-ups available)
- hackathon.md quickstart, example apps, starter datasets
- Engineers on site and on Slack

To enter
- Train with distil labs and use the model in the demo.
- Show model vs. base model on held-out examples.

Judging
- 40% technical execution (working demo + measured improvement)
- 30% real-world usefulness
- 30% creativity
- Bonus: vibes

Pitfalls
- "Offline" vs. "4 partner techs": use the cloud tools around the model, e.g.
  Gemini to draft/check seed examples and as the cloud comparison, Tavily to gather test inputs,
  Aikido for the security scan, Gradium for voice input (or ClickHouse for logging eval results).
- The evaluation is the product: have a before/after table early
  (e.g. "base 54% -> ours 91% on 40 held-out examples").
- Choose a task with an easy-to-score output.
- Use only synthetic or public data in seeds and test sets.

Suggested split for 3 people
- A (ML): task definition, seeds, test set by ~12:30 Sat -> start training -> eval script.
- B (app): local app wrapping the model, partner tech integrations.
- C (product): story, demo inputs, 2-min video, README, pitch.

---

## 6. General tips

- Choose the track first, then an idea where the partner tech is central.
- One end-to-end flow you can demo live in under 3 minutes.
- Draft the pitch Saturday evening, not Sunday morning.
- Sign up for partner credits before Saturday where possible.
- Add Aikido in the last hour — cheap EUR 1,000 entry.

---

## Sources
- Hackathon dashboard (login required): https://hackathons.techeurope.io/dashboard/hackathons/big-berlin-hack-350-builders-from-all-over-europe
- Previous edition on Luma: https://luma.com/bigberlinhack
- Hackathon manual (Notion): https://techeurope.notion.site/Hackathon-Manual-Big-Berlin-Hack-2706dbf0dcd780ce9622f02a9862c47c
- Distil Labs paper: https://ceur-ws.org/Vol-4200/keynote2.pdf
- distil labs overview: https://www.wearedevelopers.com/videos/1654-distil-labs-small-model-training-made-simple.md?t=113
