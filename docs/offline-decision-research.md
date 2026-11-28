# Offline decision policies: factories, gaming, and the case for fine-tuning

Research date: 2026-11-28. This evaluates an option; it does not select the project. Scope: a laptop demonstration of a fine-tuned small language model, synthetic training data, and independently measured improvement.

## Selection criteria from the discussion

The cloud alternative is a fast **System 1-like decision model**, not necessarily a deliberative chatbot. The proposed system must justify three separate choices:

1. **Local deployment:** decisions must remain available without WAN access, or measured network delay/jitter, data restrictions, or operating costs justify deployment near the environment. A fast cloud model still requires a connection; a local model is not automatically faster than a cloud accelerator.
2. **Fine-tuning over in-context learning:** learned behavior must outperform a well-prompted local base model with relevant retrieved demonstrations, or retain comparable quality while materially reducing measured memory, energy, or latency. Both approaches can run offline.
3. **A language model over a conventional policy:** the task should benefit from interpreting language, local conventions, or mixed semantic inputs. Numeric state-to-action mapping may be better served by a small policy network, rules, or optimization.

These are hypotheses to test, not benefits to assert in the pitch. Stable behavioral patterns are candidates for weights; live observations and changing requirements remain inputs; hard constraints remain executable checks. If a few sentences fully specify the desired behavior and prompting works, that candidate has a weak fine-tuning case.

## Fine-tuning versus in-context learning: required experiment

Research does not establish a universal winner. Bertsch et al. find strong retrieval/ICL performance and that fine-tuning can surpass long-context ICL with additional data, while requiring more data. [NAACL 2025 study](https://aclanthology.org/2025.naacl-long.605/)

Do not justify fine-tuning simply by claiming every request must recompute a large example prompt. Cached and retrieved context are real alternatives. Xiao et al. demonstrate an optimized many-shot ICL method with latency comparable to fine-tuning on their evaluated tasks. This does not establish support in our selected laptop runtime; it does require an honest baseline. [ACL 2025 efficient ICL study](https://aclanthology.org/2025.acl-long.1542/)

Proposed comparison, using the same small base model, quantization, device, action format, and observation access:

| Variant | Adaptation |
| --- | --- |
| Prompt baseline | Carefully written rules or a player profile |
| ICL baseline | Prompt plus demonstrations selected on a development split |
| Retrieved ICL baseline | Relevant examples retrieved locally from the same training corpus used for fine-tuning |
| Fine-tuned policy | Updated weights plus a compact task prompt and current observation |
| Conventional policy | Script, small classifier/policy network, or local solver appropriate to the task |

Give each approach a reasonable tuning effort. Freeze a separate test set before final comparison; never retrieve from it. Keep complete sessions/episodes together when splitting, and hold out state combinations. Measure both cold and warm requests, including retrieval, supported prefix caching, model/adapter switching, validation, and concurrent agents. Compare outcome quality, style fidelity where relevant, p95 latency, deadline misses, memory, and fallback frequency. Count retraining and deployment overhead when claiming a cost advantage.

**Decision rule:** continue with fine-tuning only if it improves held-out behavior at the same resource budget, or matches required quality at a materially lower resource budget. Set the acceptance threshold before measuring. If ICL meets the requirement equally well, prefer it for this use case or choose a different hackathon task.

Synthetic data provides a useful falsification test: if all demonstrations come from a short hand-written policy, give that policy to the prompting baseline too. Hiding it from the baseline would manufacture a fine-tuning advantage.

## What is supported by evidence

**Local factory AI is credible, but “factories are air-gapped” is an overstatement.** Siemens documents an AI SDK that packages models for offline shop-floor execution and an inference server running on an edge device. This establishes an available deployment pattern, not evidence that language models already perform production dispatch safely. [Siemens AI Suite architecture](https://www.siemens.com/en-us/content/architecture-hub/ai-suite/)

Siemens also offers a specifically air-gapped Industrial Edge Management product for disconnected environments. Its existence supports “some sites require disconnected operation,” not a claim about all factories. [Siemens air-gapped product](https://www.dex.siemens.com/edge/build-your-solution/industrial-edge-management-air-gapped)

A more broadly defensible story is outage resilience: Siemens describes an edge/cloud architecture where local models, calculations, buffering, visibility, and alarms continue through internet interruptions, with later cloud synchronization. Local inference need not imply that the whole factory permanently rejects cloud services. [Siemens Industrial Edge and AWS architecture](https://www.siemens.com/en-us/content/architecture-hub/aws-ot-it-integration/)

**“Real time” needs a specified deadline.** NIST says acceptable delay and jitter depend on the installation, and some OT requires deterministic responses. It also describes availability constraints and increasing connectivity, while recommending OT/corporate separation. A language model's average laptop response time does not establish a hard deadline guarantee. [NIST SP 800-82r3, printed pp. 28–29 and 66](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-82r3.pdf)

**Scheduling is a real, already-served industrial problem.** Siemens Opcenter supports resource availability, different machine speeds, sequence-dependent changeovers, customer/quality material constraints, and up-to-the-minute operator work lists. These are realistic sources of site specificity. They also show why an existing scheduler is a necessary baseline. [Siemens Opcenter Scheduling](https://www.siemens.com/en-us/products/opcenter/advanced-planning-scheduling-aps/advanced-scheduling-software/)

## Proposed task: next-job dispatch after a disruption

**Proposal, not a claim about a deployed plant:** simulate a small packaging or machining cell with three machines, a queue of jobs, material availability, due dates, changeover costs, and one unexpected event. At each machine-idle/event boundary, choose the next permitted job or wait. Examples of events: a machine becomes unavailable, a delivery slips, or a priority order arrives. Do not make the model diagnose or clear a physical fault.

Use an event-driven simulation with a deliberately generous decision deadline, initially **five seconds**, and processing operations lasting simulated minutes. Five seconds is a project design assumption to test on the actual laptop, not an industry standard. If inference misses the deadline, a deterministic policy acts. Emergency stops, motion control, interlocks, and low-level control remain outside this model's task.

An attractive demo: two identical miniature factory simulations receive the same disruption. The baseline dispatcher and fine-tuned policy produce different queues. Show late orders, throughput, changeover time, and invalid proposals while disconnecting internet access. Use paired seeds so the comparison is reproducible rather than a selected lucky run.

### Site-specific data that can actually teach something

| Site information | Synthetic construction | Intended learning |
| --- | --- | --- |
| Machine capabilities and speed differences | Explicit machine/product matrix | Match work to locally useful resources |
| Changeover dependencies | A→B and B→A setup costs, including asymmetry | Avoid locally expensive sequences |
| Due-date and customer priorities | A declared weighted-tardiness objective | Trade off urgency and throughput |
| Shift constraints and material holds | Simulator state with allowed actions | Choose among currently feasible jobs |
| Local language and shorthand | Paraphrase state-equivalent notes in German/English | Interpret familiar operator expressions |

Keep current availability, stock, deadlines, and capability revisions in the input; do not expect weights to remember live facts. Keep hard rules in executable code. Fine-tuning can target consistent interpretation and action selection; a changed safety or production rule should not require retraining before it is enforced.

If all inputs are clean numeric state and fixed rules, a language model is a weak default choice. A compelling reason for this architecture would be handling local operator language while producing a compact action vocabulary. Even then, compare against **language extraction followed by a solver**, which may be the better design. Whether full policy distillation wins is an experiment, not a premise.

## Labels: generate outcomes with a simulator and solver

Google's OR-Tools job-shop example models ordered operations, exclusive machine use, and non-overlapping execution, then optimizes makespan. Its basic example is a starting point; alternative-machine choices, breakdowns, changeover costs, and weighted lateness require explicitly extending the model. [OR-Tools job-shop guide](https://developers.google.com/optimization/scheduling/job_shop)

**Proposed generation pipeline:**

1. Write the simulator, objective, and feasibility rules first. Enumerate a small legal action set for each sampled state.
2. Label states with a sufficiently budgeted local solver or short exhaustive search. Log solver status and objective bounds; distinguish a proven optimum from a feasible or timed-out solution.
3. For uncertain future events, evaluate candidates over sampled futures drawn from a declared distribution. The teacher sees the same present information as the student; do not give it the eventual random failure sequence.
4. Use a language teacher only to express or paraphrase the state, keeping the solver-selected action immutable. Reject paraphrases that change quantities, constraints, or events. Treat Distil-generated action labels as unverified until checked independently.
5. Store state, allowed actions, chosen action, teacher status, objective, and simulator outcome. Split by entire generated episodes and seeds before paraphrasing; hold out disruption combinations and parameter ranges.

Do not claim that copying an optimal full-information teacher will beat that teacher on its own objective. The possible advantage is a measured speed/quality tradeoff against a limited-time planner or a simpler heuristic. On this small demo, the solver may already be faster and better.

## Baselines, validation, and scoring

| Comparison | What it answers |
| --- | --- |
| FIFO, earliest due date, shortest processing time, and a setup-aware rule | Does the model beat straightforward local dispatch? |
| Same small base model with a tuned prompt, few-shot examples, and locally retrieved examples | Did fine-tuning beat credible in-context alternatives? |
| Fast cloud policy with the same observable inputs, including connectivity disruption tests | Is quality retained and does local deployment improve availability or measured end-to-end delay? |
| Local time-budgeted OR-Tools/rolling-horizon planner | Why use a learned policy instead of optimizing locally? |
| Larger-budget solver/search | What quality is attainable, with bounds where available? |

For this discrete task, rolling-horizon scheduling is the direct comparison. Classical MPC is more relevant if the scope shifts to continuous process control; changing the problem to justify an SLM would weaken the hackathon.

The model returns only an action identifier from the current legal-action list. Constrained decoding/action masking, if supported by the chosen inference runtime, reduces malformed or unavailable choices. Independently validate every proposal against current state; on an invalid output, stale state, or timeout, use the fallback. A mask protects represented feasibility rules, not global optimality or unmodeled physical safety.

Report raw invalid-output rate **before fallback**, fallback rate, schema accuracy, deadline misses, measured end-to-end p50/p95/max latency, and outcome metrics over held-out episodes. Prefer weighted lateness and on-time completion as the main operational metrics; report throughput and changeovers alongside them. One-step action agreement is supplementary because several actions can be equally good. Use the same validator and timeout policy for all learned-model comparisons.

## The distinction that also matters for gaming bots

State/action recordings teach **behavioral imitation**: what the demonstrator tends to do. They do not by themselves establish that the behavior wins more games or improves production. Outcomes, an objective, and environment rollouts are needed to make that claim. This leaves room for separately useful “plays like this person” and “performs better” products.

Sequential decisions also change later inputs: a policy's own mistakes can lead it into states absent from its training demonstrations. Ross, Gordon, and Bagnell formalize this issue and introduce an iterative imitation-learning approach addressing the induced state distribution. [DAgger paper, AISTATS 2011](https://proceedings.mlr.press/v15/ross11a.html)

**Hackathon implication:** evaluate whole episodes, then collect student-induced failure states and ask the solver to relabel them if another training iteration is practical. Do not report random row-level train/test accuracy as sufficient evidence of a good autonomous policy.

## Decision guidance

The strongest factory pitch is **“local, site-specific dispatch assistance that continues through an internet outage”**, with language interpretation plus measurable scheduling outcomes. The weakest is “an LLM controls machinery in real time because factories have no internet.”

Before committing, build 20 varied solver-labeled cases and run the prompted/retrieval-augmented base model, a heuristic, and the local solver. This is a smoke test, not enough for a final performance claim. Continue only if there is measurable fine-tuning headroom, a plausible useful language component, and a laptop latency budget. Synthetic demonstration data avoids disclosure concerns during training. If a future version trains on actual factory data through a cloud service, “local inference” alone does not imply that the training data stayed onsite.

## Gaming: a teammate trained on decisions

### Established precedents and their limits

KRAFTON describes PUBG Ally using an on-device 2B SLM for event-driven coordination, with a behavior tree handling reflex gameplay. Its narrow game specification is distilled from a teacher. This supports local tactical inference, but PUBG itself is an online game: it does not establish a fully offline game experience or a benefit from per-player fine-tuning. [KRAFTON/NVIDIA technical interview, June 2026](https://developer.nvidia.com/blog/how-krafton-built-pubg-ally-a-co-playable-character-powered-by-nvidia-ace)

Unity documents learning from observation/action demonstrations and embedding trained policies for local inference. These are policy-learning precedents, not evidence that a language model is required. [Unity ML-Agents overview](https://github.com/Unity-Technologies/ml-agents/blob/develop/com.unity.ml-agents/Documentation~/ML-Agents-Overview.md)

AI Arena's own whitepaper describes purchasing and training fighters through imitation learning. It also states that battles run on its servers. This is an adjacent product precedent, not proof of offline inference, SLM fine-tuning, or demand for a cross-game model marketplace. Its linked documentation site was unavailable during this review. [AI Arena/NRN whitepaper](https://whitepaper.nrnagents.ai/introduction/the-creators-of-ai-arena)

### Proposed hackathon task

An offline single-player or local co-op tactical game with one learned teammate. At meaningful events, choose among a small set of macro-actions: cover an ally, revive, retreat, collect supplies, defend an objective, or wait. Engine code executes movement, collision handling, and immediate reactions. The language model receives a compact observable state, short relevant history, and optional player commands. Test the actual decision deadline on the laptop; no game-tick latency claim.

**Fine-tuning hypothesis:** demonstrate recurring, conditional player behavior that is difficult to capture with a short profile or a few nearest examples. Examples include when a particular player abandons loot to protect a teammate, trades health for position, or prioritizes an objective over a rescue. A label such as “aggressive” or a preference such as “likes rifles” is weak justification: first try a prompt or a stored preference.

The marketplace concept becomes **downloadable, game-specific learned behaviors**. An artifact needs the model/adapter, compatible base model, game and observation/action-schema version, supported hardware, and held-out evaluation. It will not automatically transfer to another game's rules or API. Adapter sharing and switching overhead must be measured; do not assume many NPCs can each host a separate multi-billion-parameter model.

Local execution is most defensible for an explicitly offline game, LAN co-op without internet, or a game sold with downloadable behavior packs that must remain usable after purchase. Cloud training and marketplace download can occur beforehand. An always-online competitive game is a weaker offline story, even when local inference reduces a separate model-service dependency.

### The actual decision dataset

Record structured engine observations rather than relying on gameplay video:

```json
{
  "episode_id": "session-017",
  "policy_id": "player-A",
  "observation": {"health": 35, "ally_downed": true, "cover_available": true},
  "recent_events": ["ally requested help"],
  "available_actions": ["cover_ally", "revive", "retreat"],
  "chosen_action": "cover_ally",
  "outcome": {"ally_survived": true, "objective_completed": false}
}
```

This abbreviated row illustrates the format, not a sufficient state representation. Observations must include what is needed for the decision and only what the player knew at that time. Outcomes are labels for analysis, not future information fed into the policy. Record timestamps and action availability to align decisions with the state that caused them.

For a weekend prototype, build two explicit synthetic styles and generate demonstrations in the simulator, then let a teammate supply/correct real decisions. Use simulator outcomes to assess competence and separate held-out user decisions to assess imitation. Synthetic styles alone establish controlled policy learning, not cloning of a real person's behavior. Keep a direct scripted-style baseline and give the style description to the ICL baseline.

**Demo proposal:** identical scenarios, same base model with retrieved examples versus the fine-tuned policy; show outcome and style differences, measured delay, and continued operation after disconnecting. The marketplace is a possible product extension; first establish that a learned behavior is useful enough to download.

## Comparison for the next selection round

| Candidate | Strongest local argument | Plausible fine-tuning argument | Main falsifier |
| --- | --- | --- | --- |
| Player-specific tactical teammate | Offline play must remain functional | Rich repeated conditional decisions learned from demonstrations | A profile plus retrieved examples imitates equally well, or a small numeric policy is better |
| Site-specific factory dispatcher | Decisions continue when WAN is absent | Stable local interpretation and dispatch behavior under a measured compute budget | Rules, ICL plus a solver, or a local scheduler already solve it better |

Current judgment: gaming is easier to demonstrate interactively without external domain access; factories offer a credible continuity-of-operations story but require stronger domain validation. Neither yet has evidence that fine-tuning beats ICL. The first experiment should resolve that question before substantial UI or marketplace work.
