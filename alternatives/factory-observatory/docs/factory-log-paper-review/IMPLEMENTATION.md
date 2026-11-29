# Factory Observatory implementation contract

> Historical v1/v2 implementation record. The active experiment is [v3](../../experiments/factory-diagnostics-v3/README.md), with corrected rendering, audited teacher labeling and two student sizes. The user superseded the original $40 cap with authorization to use the existing Distil account balance (no top-up). V2 scores are excluded from v3 selection. Training and final evaluation status must be read from current receipts; this historical document does not establish completion.

Authorized 29 November 2026: execute end to end without routine questions; prioritize paid training early and build visual Three.js simulation concurrently. Cumulative spending ceiling $40 including previous $0.42337 industrial-QA run. No publication or external communication required: local application and inference.

## Fixed v1 contract

- App: `apps/factory-observatory`, Vite + TypeScript + Three.js (React optional). Local backend owned by root agent. No external CDN dependency in final demo.
- Experiment: `experiments/factory-diagnostics`. Python deterministic simulator and isolated run-family splits; same events drive visual playback and model inputs.
- Six labels: `normal`, `material_starvation`, `transfer_jam`, `cap_feed_interruption`, `inspection_sync_fault`, `insufficient_evidence`.
- Stations: `infeed`, `filler`, `capper`, `inspection`, `outfeed`.
- Model: `Qwen3-4B-Instruct-2507`; generative `question-answering`, short label output for first training. Evidence is shown from the input and simulator oracle separately, not claimed as model rationale. This bounded label-only first version gets training started early; structured model explanations can be a later explicitly scored change.
- Train/dev/test: target 600/60/240 independent runs, balanced six ways; paired source/retrofit renderings stay in each run's partition. No expanding final test based on results. Distil upload test = development; final test remains local and is evaluated independently. Early platform scores are dev metrics, not final results.
- Observation: up to 20–30 causal events plus 0–2 grounded maintenance/shift notes. All note timestamps at/before cutoff, no hidden injected fault names or future facts. Normal includes recovered faults. Each input includes site profile/timing and every fact needed for its label. Partition manifest and labels private from inputs.
- Canonical runtime data: `experiments/factory-diagnostics/data/episodes.json` is an object with `version`, `labels`, `episodes`; each episode has `id`, `family_id`, `split`, `variant` (`source`/`retrofit`), `duration_s`, `cutoff_s`, `condition` (oracle, never sent to model), `events` and `notes`, `profile`, `input`, `evidence_ids`. Events: `{id,t,station,kind,message,values}`. Notes: `{id,t,station,author,text}`. `values` contains observable numbers/booleans only; private injection schedule is separate.
- Scenario playback visuals derive from event values and active interval: movement, bottle queue, capper activity, inspection pulse, hold/recovery. View explicitly says simulated. Demo run selections do not alter frozen evaluation.
- UI data API root backend: `GET /api/state` returns `{episodes, labels, dataset, training, evaluation}` (may load fullepisodes initially); `GET /api/status`; `POST /api/predict` with `{episode_id, model:'base'|'tuned'}` returns `{mode:'live'|'recorded'|'unavailable', model, prediction, latency_ms?, error?}`. Never substitute oracle for unavailable model. `GET /api/evaluation` returns results; downloadable dataset files accessible through `/api/download/{split}`. Backend may add schema fields compatibly.
- Evaluation JSON: `status` (`pending`, `complete`, `invalid`), `verdict` (`PENDING`, `GO`, `NO_GO`, `INCONCLUSIVE`, `INVALID_RUN`), `metrics` with cells `base_source`, `base_retrofit`, `tuned_source`, `tuned_retrofit` each `{accuracy,macro_f1,valid_rate,n,per_class}`, `predictions` entries `{episode_id,model,prediction,correct,mode}`, `gates`, `limitations`.
- One Distil worker owns submissions and spending ledger. Price every paid action; persist submission intent/id; no duplicate uncertain submissions. First job after parent data integrity approval (not new user approval). No teacher-generated labels replacing simulator truth. Initial simulator supervision is SFT; call it distillation only if teacher augmentation actually occurs and is audited.

## Owners

Simulator agent: simulator/data/test files only in experiment (`simulator.py`, `prepare.py`, `test_simulator.py`, `data/`, `dataset/`, `SAMPLES.md`).
UI agent: app directory only, frontend and Three.js scene.
Distil agent: experiment `distil_run.py`, `training/`, `RUN_LOG.md`, deployment assets; model job/evaluation operations. Coordinate final input file names with simulator agent.
Root: backend, scoring, integration, review, local launch, final documentation and verification.

## Implemented pilot

The runnable experiment is documented in [the factory README](../../experiments/factory-diagnostics/README.md). The frozen revision is `v2-raw-evidence`: 20 visible events and one grounded shift note per observation. Diagnostic duration counters were removed before training; the oracle reconstructs persistence from timestamps. There are 720 uploaded training rows, 120 development rows, and 480 local final observations.

The frontend uses recorded bottle identities to reconstruct continuous paths between stations. A frame audit matched station queue counts across all 1,800 paired episodes and 36,682 snapshots. Replay is explicit, stops on comparison, and does not create additional independent evaluation samples. Both models receive the fixed cutoff window rather than whichever playback frame happens to be on screen.

The first Distil run was submitted for $0.2297565; cumulative authorized experiment spend is $0.6531265. This is simulator-supervised fine-tuning, without teacher-generated labels. Training status, final metrics and the verdict are read from their actual artifact files, never pre-filled.

Runtime checks include the built browser interface, live base inference, final-test access controls, invalid request rejection, and 28 automated simulator/API/evaluator tests. Remaining end-to-end checks are adapter inference and the completed independent comparison. The dataset shares simulator mechanisms and a finite phrasing vocabulary across partitions; it cannot establish real-factory reliability or the impossibility of a tailored rule-based solution.
