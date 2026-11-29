# Factory simulation and adaptation experiment

Status: proposed design, 29 November 2026. No simulator, new dataset, paid job, or factory model has been built by this document. See [paper comparison](README.md) for the evidence behind the recommendation and [project brief](../local-slm-demo-project-brief.md) for the agreed requirements.

The completed [factory-synthesis review](synthetic-factory-methodology.md) selects TwinFlow as a precedent for controlled faults and recovery, with HAI-CPPS implementation safeguards for separating observations from private truth. These support the construction method, not our text task's performance or physical fidelity. First implement only 12 scenario families (two per proposed label), inspect early/decisive/recovery cutoffs, and validate the simulator before producing the full dataset below.

## The scenario

A line technician monitors a small bottle-packaging cell. Controllers, sensor gateways and operator notes arrive in different text formats. A local generative model groups the recent evidence into a current condition and cites the relevant events. It is an advisory display, not a machine controller.

Use five stations, with deliberately simplified simulated mechanics:

```mermaid
flowchart LR
  I[Infeed conveyor] --> F[Filling station]
  F --> C[Capping station]
  C --> V[Inspection and reject gate]
  V --> O[Outfeed buffer]
  H[Cap hopper] --> C
  I -. event stream .-> E[Local evidence window]
  F -. event stream .-> E
  C -. event stream .-> E
  V -. event stream .-> E
  O -. event stream .-> E
  E --> M[Base or Distil-tuned SLM]
  M --> U[Condition and supporting events]
```

The drawing and parameters describe our invented simulation, not a validated industrial process or a particular manufacturer's machine. Real-time means consuming a live simulation or replay as events arrive; no measured latency claim is implied.

## State and observations

| Station | Internal simulation state | Observable events |
|---|---|---|
| Infeed | Material arrivals, belt motion, entry/exit occupancy | Arrival, motor command/feedback, photoeye transitions |
| Filling | Bottle presence, fill cycle, completed transfer | Cycle start/end, transfer request/acknowledgement |
| Capping | Cap inventory, feed attempts, cap-present sensor, queued bottles | Feed request/result, sensor reading, cycle result, refill/recovery note |
| Inspection | Bottle identity, trigger/frame association, gate decisions | Trigger/frame identifiers, sequence mismatch, decision, resynchronization |
| Outfeed | Buffer occupancy, downstream acceptance, releases | Hold/release, occupancy changes, exit count |

Keep structured physical events separate from their text rendering. The simulation owns event times, causal relationships and fault truth. A renderer produces controller lines, gateway messages and short notes. A teacher can diversify the training wording, but it must not invent fault truth, remove required observations or alter timings/identities. Validate each rewritten example against its structured record; discard uncertain rewrites.

The model receives only information available by the observation cutoff: recent events plus a compact site profile with component roles, topology, operating mode and relevant timing limits. Both baseline and tuned models receive the same profile. If a changed configuration affects the answer, expose it; tuning must not be used to justify an impossible inference from hidden facts.

## Prediction contract

Start with five conditions and one abstention:

| Label | Observable basis at cutoff |
|---|---|
| `normal` | Product moves normally, a planned hold is explained by mode/backpressure, or a transient has recovered with subsequent successful cycles |
| `material_starvation` | Line is enabled and ready, but upstream supply remains absent beyond the configured observation interval |
| `transfer_jam` | Transfer is enabled, downstream is available, but occupied transfer sensors and lack of progress persist beyond the configured interval |
| `cap_feed_interruption` | Bottles are available, cap feed is commanded, and repeated attempts lack cap detection and completed capping cycles |
| `inspection_sync_fault` | Repeated trigger/frame associations disagree for observed bottle IDs while transport continues, without a successful resynchronization |
| `insufficient_evidence` | The available window cannot distinguish the allowed conditions or ends before persistence/recovery can be established |

Limit the first version to one unresolved primary fault per run. Keep secondary symptoms, benign holds and recovered warnings. Multi-fault diagnosis is a later extension. Do not infer hidden component breakage: `cap_feed_interruption` is an observable condition, not proof of an empty hopper or failed motor.

Suggested input: 10–30 causally sufficient events over a bounded recent interval; the simulator supplies the timing thresholds in the site profile. Use a token cap chosen on development data. If truncation removes essential evidence, abstain or mark the example unsuitable rather than retaining an unsupported fault label.

Suggested generated output:

```json
{"condition":"cap_feed_interruption","evidence_ids":["e2","e3","e4"]}
```

Event references are local to each input. Return a compact JSON object; avoid uncalibrated confidence or long reasoning. The UI can attach a fixed operator-facing description to each condition. Unknown labels, extra unsupported fields, malformed JSON, or references to nonexistent events are format failures.

## Decision samples

These are hand-authored design fixtures, not generated data, released paper samples, or predictions. The profile declares a cap-feed observation interval of three seconds and an automatic recovery mode. Times below are relative to each window.

### Proposed training seed: a recovered interruption

```text
e1  0.0s capper: bottles waiting=3; downstream available=true
e2  0.2s feeder: feed commanded; cap present=false
e3  1.0s operator: cap supply replenished
e4  1.3s feeder: cap present=true
e5  1.8s capper: cycle completed for bottle 101
e6  2.4s outfeed: bottle 101 exited; next bottle advancing
```

Target: `normal`, with evidence of recovery and resumed production (`e4`, `e5`, `e6`). A warning earlier in the window does not imply an active fault now.

### Proposed development fixture: unresolved interruption

```text
e1  0.0s capper: bottles waiting=2; downstream available=true
e2  0.2s feeder: feed commanded; cap present=false
e3  1.6s feeder: retry completed; cap present=false
e4  3.5s feeder: retry completed; cap present=false
e5  3.6s capper: no completed cycles; bottles still waiting=2
```

Target: `cap_feed_interruption`; one valid evidence set is `e1`, `e2`, `e4`, `e5`. A separate fixture that ends after `e2` would be `insufficient_evidence`, not the fault label. Actual train/dev records will come from independent scenario families, not copied variants of these two illustrative fixtures.

Also build matched contrasts for the same stopped-conveyor observation: downstream hold with inhibited drive (`normal`) versus commanded movement, clear downstream and persistent occupied transfer (`transfer_jam`). Hold keyword and severity distributions comparable across labels.

## Realistic deployment shift

Use the same packaging process in two installations:

- **Source A:** one controller produces verbose, consistently formatted messages and explicit component names.
- **Target B:** a retrofit uses separate controller, gateway and inspection software. Events use different documented terminology, message structures and component aliases. Recoveries can be reported by another device, and related observations arrive interleaved with unrelated station activity.

In the first experiment, change representation and event reporting, while retaining enough observable physical evidence. Supply the alias-to-role map in both models' site profiles. Do not use arbitrary encrypted event codes or secretly change what a fault means. Numerical configuration/topology changes can be a later experiment with labels recomputed from the simulator.

Paired A/B cases derive from the same physical run and stay in the same dataset partition. Use simulated event timestamps and window cutoffs so reordering never reveals future events. Report this as **adaptation between simulated factory installations**, not demonstrated transfer from real computer-system logs to a factory. A separate computer-log benchmark can assess source log competence, but cannot establish the factory source baseline.

The source-capability and target-drop claims remain hypotheses. Check on development cases whether the selected supported base is competent on A. If not, the one-training-run source-to-target story is blocked. Either report an ordinary factory-specialization experiment, or price an explicit two-training-run variant: model A trained from the catalog base on source training incidents, model B independently trained from that same base on source plus target training incidents. Compare A and B on untouched tests and call this retraining for adaptation, not checkpoint continuation. Hold training budget and recipe comparable where practical and disclose differences. Actual continuation would require separate platform verification. Do not manufacture source competence from a paper's score or force a drop by hiding evidence.

## Dataset construction and separation

Proposed initial scale, adjustable before final test inspection:

| Partition | Independent scenario families | Purpose |
|---|---:|---|
| Training seeds | 60, approximately 10 per output label | Teacher-assisted expansion within the training partition |
| Development | 60 | Prompt, observation-window, renderer and one training-setting decision |
| Final test | 240, approximately 40 per output label | Frozen confirmatory evaluation, one designated cutoff per run |

Generate both A and B views for each family. Keep seeds, derivatives, recovery variants and text paraphrases grouped. Expansion to roughly 300–600 training records adds linguistic/operating variation, not independent test evidence. No teacher receives development/test runs as examples, traces or retrieval context. Teacher-generated labels never overwrite the simulator oracle.

Split at the scenario-family level before any rendering or expansion. Group by causal schedule, parameter bundle and run seed; a new random seed alone does not establish independence. Reserve distinct operating-parameter combinations and some renderer expressions for test while preserving label coverage. Check normalized event-sequence and text duplicates across partitions. Training and test may share the same simulation mechanisms; clearly disclose that this is not generalization to unknown fault physics.

Build final test from an isolated deterministic generator and frozen seed manifest. Test truth is derived from structured events plus an explicit visibility/sufficiency check; a hidden injected fault is not enough. Store a set of acceptable evidence combinations, not one arbitrary exact list. Evidence scoring requires at least one complete valid combination and no unsupported citations. Keep an independent review of a sample of labels and minimal contrasts to catch oracle mistakes.

## Checks against an artificial task

Evaluate inexpensive baselines using the same allowed observations: severity/keyword rules, and a training-only bag-of-events or bag-of-words classifier. Include a documented small contextual state-rule baseline if the chosen labels are readily expressible that way. A simulator necessarily has programmed rules; it cannot prove that a rule-based solution is impossible.

The potential SLM benefit is adapting interpretation of varied operational language and relationships without maintaining every vendor text parser. Local inference supports offline operation and keeping inference data on the site. Those are product motivations, not measured superiority. If simple baselines already solve both installations, report that the task does not demonstrate a compelling need for tuning. Do not rescue it with arbitrary obfuscation.

The user's subsequent refinement is to investigate **naturally unstructured evidence**, rather than manufacture language difficulty from clean signals. Fixed-schema measurements and known thresholds remain good inputs for conventional models or rules. Candidate language inputs include authentic-style multi-vendor diagnostic messages, multiline exceptions and short maintenance/operator notes, only when they convey observable facts available at the cutoff. Do not convert a complete numeric feature table into verbose prose merely to make an SLM necessary. A diagnostic bundle may combine structured measurements with free text; the language model's role is interpreting that text and connecting evidence. No superiority over conventional ML is assumed. Public examples and usable label boundaries will be documented separately before choosing the renderer's content.

## Distil experiment and verdict

Use the recommended supported base from [the comparison](README.md), with `question-answering` and a compact JSON output. Compare a development-selected baseline prompt, including training-only few-shot examples if helpful, against the tuned model under that same frozen prompt. Distil's current [configuration](https://www.distillabs.ai/docs/reference/config/) supports LoRA/QLoRA; local QLoRA rehearsal is unnecessary.

Teacher expansion applies only to training. Price expansion, training and evaluation before submission. Initial training proposal: one short QLoRA/SFT run, two epochs; use platform-supported settings and development evidence. This is an adaptation, not the papers' exact training recipe. No DPO, reinforcement stage or custom classifier head is required. Save deterministic local metrics even if the platform also returns judge scores.

Evaluate four cells: baseline on A and B; tuned model on A and B. Primary metric is macro-F1 across all six outputs, with each per-class precision/recall and raw count reported. Also report fault-only recall, false alarms on normal runs, output validity, abstention behavior and grounded-evidence success. Invalid output counts as incorrect, never silently disappears from the denominator. Bootstrap paired *scenario families*, not individual replay windows, for uncertainty.

Suggested hackathon thresholds to freeze before final evaluation (engineering choices, not paper-derived standards):

- Baseline source macro-F1 at least 0.75.
- Source-to-target baseline drop at least 0.10 macro-F1.
- Tuned target macro-F1 at least 0.80 and improvement at least 0.10 over baseline target.
- Positive lower bound of a 95% paired-bootstrap interval for target macro-F1 gain.
- Source retention loss no more than 0.05 macro-F1.
- Valid outputs at least 99%; correct grounded evidence at least 90% of all test runs.
- Fault recall at least 80% for each of the four fault classes; normal false-alarm rate at most 10%.

These numbers are proposed, not yet an agreed frozen protocol. Small per-class test samples make conclusions coarse; publish counts and uncertainty. Real-world class prevalence is not reproduced by a balanced synthetic test.

Verdict: `GO` only when the frozen shift-and-recovery gates pass. `NO-GO` for an otherwise valid run missing a performance gate, `INCONCLUSIVE` for insufficient evidence or unresolved uncertainty, `INVALID RUN` for split/oracle/prediction-integrity failures. If there is no baseline drop, explicitly report that shift was not demonstrated even if tuning gives an ordinary gain. A readable report must explain each gate and link per-example predictions.

## Demo first, model second

1. Build a modern factory scene against fixed event fixtures: animated bottles, five stations, interleaved log stream, source/retrofit toggle, and side-by-side baseline/tuned result cards.
2. Build the simulator and text renderer as the single source for scene state and events. Keep physical truth private from the inference input; expose it separately to the evaluation/UI for transparent comparison.
3. Wire a stable interface: event-window ID, site profile and visible events in; condition, evidence IDs, model identity and execution status out. Mock, cached and live output modes must be visibly distinct.
4. Connect actual baseline and tuned predictions. Show a typical improvement and a remaining failure, with aggregate untouched-test metrics; do not present a hand-selected success as the verdict.
5. Verify model export and local serving on the actual demo machine. Replay pace may be slower than simulated time. Do not promise real-time industrial throughput without measurement.

Deliverables for implementation: simulator specification and seed manifest; split and oracle checks; train/dev/test examples; bounded Distil runner; four-cell per-case predictions and verdict; local inference adapter; interactive factory replay. Research and design are complete only when the accompanying comparison and paper audits are present; implementation is a separate next step.
