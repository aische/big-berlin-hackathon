# Independent methodology audit

Audited 29 November 2026. This is a code and train/development audit, **not an approval of final performance**. No final-test prediction values or model aggregate scores were opened. No paid calls, submissions, inference requests, dataset regeneration, or fingerprint-bound implementation edits were performed by this auditor. The only writes are audit documents.

Reviewed the original experiment's `README.md`, `policy.json`, `evaluate.py`, `server.py`, `simulator.py`, `prepare.py`, tests, training contract/configuration, teacher-check runner, and workflow audit. Also inspected the developing v3 rendering fix and selection protocol. V3 remains under construction; fixes below require release verification.

## Findings requiring action

### P1 — Original retrofit wording encodes label groups

`factory-diagnostics/simulator.py:45` computes the physical seed as `1729 + split_offset + index*6 + label_index`. At line 259 it passes that seed to the renderer. The parity-dependent synonyms therefore expose a deterministic three-label grouping, unrelated to physical evidence:

| Wording | Labels | Train / development observations per label |
| --- | --- | --- |
| Receive permit / Acquire | normal, transfer_jam, inspection_sync_fault | 100 / 10 |
| Entry permission / Strobe | material_starvation, cap_feed_interruption, insufficient_evidence | 100 / 10 |

Reproduced by reading only `data/train.jsonl` and `data/dev.jsonl`. Rewriting the synonyms while preserving raw events leaves the oracle answer unchanged. This is a spurious shortcut; absence of literal gold labels does not make the benchmark free of label leakage. It need not fully solve all six classes to invalidate an unqualified language-generalization claim.

**Disposition:** root accepted the finding, preserved the pilot, and excluded it from v3 model selection. V3 now uses a separate, stratified `rendering_bit`; code and manifest show equal synonym frequencies within each split/class. The simulator owner added a phrase-only chance-level check. Release must verify renderer independence, semantic invariance, and fresh frozen provenance before new jobs.

**Holdout provenance:** the first v3 draft retained the original physical RNG/lattice. A new renderer version is not a newly independent physical holdout. Reuse is defensible only with an accurate record that original final outputs were never inspected. Root explicitly approved reuse of the same 900 underlying families because the incomplete original final run was stopped without inspecting its predictions or aggregate scores. The simulator owner reports that the v3 manifest now states this audit-driven rendering revision. This resolves the provenance decision; the release must preserve that disclosure rather than call the holdout physically new.

### P1 — Pending final results bypass the interactive seal

`evaluate.py:347–361` serializes final metrics and prediction rows even when coverage is incomplete and status is `pending`. `server.py:51`, `state()`, `/api/status`, and `/api/evaluation` expose that object unchanged. Thus a completed base-only run, or a missing tuned arm, can reveal final-test feedback while `final_test_sealed` is still true. The previous UI also rendered any available pending metrics.

Reproduced safely with a mocked pending evaluation containing sentinel metrics/predictions: `server.state()` simultaneously returned `final_test_sealed=True` and the full sentinel object. No actual final result was read.

**Disposition:** root owns the v3 fix. Pending public responses must contain only status and safe progress counts, never final labels, scores, examples, or predictions. Publication requires a matching frozen selected-model record and complete paired four-cell coverage. Apply this consistently to state, status, evaluation, download, and demo-prediction routes. A stale complete result or `invalid-run.json` must not unlock a different/current dataset.

### P2 — Teacher/student exact-match normalization differs

`teacher-checks/run.py:96` deletes all whitespace; `server.py` strips only leading/trailing whitespace. For example, `transfer_ jam` becomes a correct teacher answer but remains an invalid local student answer. The judge wording "after removing whitespace" is also ambiguous.

**Required before v3 comparison:** choose and record one normalization, preferably edge trimming only for these exact labels, and apply it to teacher, local student, references, validity, and selection. Re-score stored development outputs consistently; do not change answers or tune normalization to final results.

### P2 — Resume provenance omits evaluator and runtime build binding

The pilot binding hashes data, training rows, prompt, policy, base/adapter files and `server.py`; it does not hash `evaluate.py` or bind the llama runtime build. Runtime path/alias/adapter checks are useful but do not by themselves detect a changed binary, a model file overwritten after loading, or scoring-code changes during a resumable run. Runtime build metadata is recorded per row, not enforced in the binding.

**Required for stronger reproducibility:** freeze evaluator code and runtime identity before final inference, reject mismatched resume identities, and verify base/adapter files after loading or use immutable artifact paths. Bind both arms to the same base checkpoint, decoding, task prompt, dataset and scoring policy. In particular, a selected 0.6B student must be compared with its matching 0.6B base, not the existing default 4B base.

## Checks that passed or are appropriately bounded

- **Observable oracle:** all 1,320 original train/development views were rechecked using only the last 20 visible events, profile and contemporaneous notes; zero oracle/label mismatches. Fields needed by predicates are represented by event text or explicit constant profile context. No future evidence or derived diagnostic counters are required by the oracle.
- **Split unit:** train/development family intersection is empty. Source/retrofit views remain paired by family. Generator and upload validators explicitly exclude final inputs from training/development uploads. Final-file content was not independently inspected in this audit; this conclusion combines inspected validation code with train/development fixtures.
- **Physics and ambiguity:** tests cover conservation, ordered processing, early symptoms, recovery, hold authorization, future-event invariance and persistence. Removing an authorization note makes a held line abstain instead of silently inferring intent.
- **Model boundary:** tests confirm identical visible input plus task prompt, no oracle sent to the model, base request `lora=[]`, tuned request requiring adapter 0, and invalid text remaining invalid. Actual runtime adapter isolation still needs the loaded v3 artifact release check.
- **Metrics:** exact accuracy, six-class macro F1 and invalid-output denominators are coherent. The paired target bootstrap resamples physical families with aligned base/tuned answers, rather than treating paired source/retrofit views as independent. GO requires declared gain, target quality, fault recall, validity, source retention, false-alarm and positive uncertainty gates. Shift/degradation is a separate claim. These are synthetic demo criteria, not industrial safety certification.
- **Normal false alarms:** the code deliberately counts predicted fault labels, excluding abstentions; total normal error and abstention rates are separately reported. Preserve that definition visibly. Do not interpret the false-alarm gate as a bound on every normal-case error.
- **Conventional baselines:** NB trains on the same submitted training rows and does not tune on development/test. However, it discards numbers/timing; the keyword baseline is explicitly context-blind. They are limited controls, not strong evidence that an SLM is needed or superior to a contextual parser. Documentation correctly acknowledges that a tailored parser can implement this closed-world oracle.
- **Selection:** the developing v3 `training/SELECTION_PROTOCOL.md` excludes the confounded pilot, uses development-only qualification/ranking, compares matching local bases, and requires a frozen selected-model record before final tuned inference. Its two-repeat tolerance is correctly described as an operational rule, not a statistical confidence interval.
- **Generation:** the pilot is simulator SFT, not teacher distillation. The first copied v3 config still has zero generation targets and a format-only validator. That copied draft is not evidence of completed teacher-supervised data generation. The follow-on worker must provide accepted-row lineage, teacher output, independent semantic/fact validation, rejected-row counts and training-only membership before such a claim.

## Executed verification

`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest test_simulator.PhysicsTests test_server test_evaluate -v` passed **26 tests**. The frozen-dataset test class was deliberately not executed because it loads the entire combined final dataset. Separate read-only train/development checks reproduced the wording issue, found zero oracle mismatches and zero family overlap, and mocked the pending-result exposure.

## Release gates for the corrected experiment

1. Verify independent renderer nuisance, per-class balance, causal-window sufficiency, paired family separation, and immutable dataset/prompt/judge hashes. State precisely whether physical holdout scenarios are new or uninspected reused scenarios.
2. Audit the 128-row generation smoke semantically before expansion; ensure no fault names, invented facts, altered timings, or label-dependent filler wording enter inputs. Teacher answers must be checked against independently grounded simulator truth.
3. Record the complete development-only selection decision, candidate hashes, matching base, normalizer, decoder, policy, evaluator and runtime identity before accessing final results.
4. Confirm pending final APIs expose progress only; no final feedback is available to candidate selection. Publish only complete, aligned four-cell results bound to that selection. Treat mismatches as invalid, not a partially successful comparison.
5. Demonstrate actual loaded local base and selected tuned inference, including a wrong answer or unavailable path when it occurs. Never substitute simulator truth or a recorded answer for live output.
6. Report the actual verdict, teacher comparison, contextual-baseline limitation and synthetic distribution boundary. Keep pilot and corrected experiment artifacts separate.


## Supplementary experiment addendum — 29 November 2026, 12:42 UTC (before final publication)

This dated addendum preserves the original audit above as a historical finding record. Factory Observatory is supplementary interactive-UI and fine-tuning methodology evidence, not a replacement for the submitted FL-200 project on origin/main or its official YouTube video `QsdodALvFpA`. The authorized packaging adds `alternatives/factory-observatory` on main, with only an appended README link/screenshot section outside that directory; the existing implementation, existing README content and official video remain intact. Relative links below preserve the supplementary package's internal tree. This update does not retroactively describe the initial audit as a completed release review.

Both declared students completed Distil training on the same **2,144 rows: 720 simulator-supervised views plus 1,424 accepted teacher labels**. The first 128-row labeling smoke failed its class-retention gate; the second passed after a bounded clarification of training-only labeling guidance. The full labeling run rejected disagreements instead of replacing them with oracle labels. The [training lineage](../../experiments/factory-diagnostics-v3/training/TRAINING_LINEAGE.md) and [public run receipt](../../experiments/factory-diagnostics-v3/training/PUBLIC_RUN_RECEIPT.json) record both successful jobs, QLoRA configuration, artifact hashes, teacher retention and accounting distinctions.

Development-only selection froze **Qwen3-4B-Instruct-2507** with its matching base and adapter. The selected local launcher was confirmed on model port 8081/API port 8787; the [verification note](../../experiments/factory-diagnostics-v3/qa/verification.md) records actual base inference, safe process reuse/cleanup, selected-artifact wiring, and tests. The user deadline prompted a pre-final balanced subset of **120 physical families, 20 per class, both views retained: 240 observations per model**, not a completed 480-view full test. The plan is embedded in the frozen selection and bound by canonical SHA256 `aef7ecb631a411af2158709b4a9a71222ea12cf23badf76929b3af9a2a0588c3`.

The corrected implementation uses edge-whitespace trimming consistently, binds evaluator/inference code and runtime build on resume, and seals partial final metrics/predictions. Publication requires the frozen selection and complete four-cell coverage (120 per cell). Forty-eight consumer tests plus focused subset/publication checks passed before final inference. The v3 renderer corrects the original wording leak while retaining the same physical holdout; no claim of a new independent physical test is made. The earlier incomplete pilot remains excluded.

**Pending at this timestamp:** the complete local base/tuned final comparison, aligned final teacher/control report, and completed video. The [video package instructions](../../experiments/factory-diagnostics-v3/video/README.md) distinguish existing previews from the final MP4 and require published metrics for score scenes. No partial final prediction values or performance aggregates were inspected for this addendum.

**Unresolved supplementary-experiment limits:** real-world factory validation has not been performed; an isolated network-disconnected offline test has not been run (local inference and bundled assets alone do not prove that test); current applicability/satisfaction of the umbrella event's four-partner eligibility rule remains unverified. This addendum does **not** certify that all competition rules are met or that a submission has been accepted.


### Published supplementary outcome — 29 November 2026, 12:54 UTC

The complete local comparison is now published, together with the aligned teacher and matched-training control: [final report](../../experiments/factory-diagnostics-v3/RESULTS.md) and [public aggregate results](../../experiments/factory-diagnostics-v3/FINAL_RESULTS.json). Both local arms cover the same frozen **240 observations / 120 families**, with **120 observations in each of four cells**. The selected 4B student's updated-equipment accuracy rose from **29.2% to 100.0%** and original-equipment accuracy from **39.2% to 99.2%**; all four cells had 100% valid label output. Updated macro-F1 gain was **0.854**, with paired-family bootstrap 95% interval **[0.823, 0.889]**. The predeclared adaptation verdict is **GO**; the separate equipment-shift claim is **NOT_DEMONSTRATED**, because the base did not establish source competence. These are results on the declared balanced synthetic subset, not the unused full final pool or a real factory.

The aligned teacher scored 74.2% original / 64.2% updated accuracy; the exact-student-training unigram NB scored 66.7% / 85.0%. Those controls and the weaker seed-only/keyword references are reported without claiming universal language-model superiority; a tailored contextual parser can implement this closed-world oracle. The [completed supplementary video](../../experiments/factory-diagnostics-v3/video/factory-observatory-demo.mp4) and its [capture notes](../../experiments/factory-diagnostics-v3/video/README.md) accompany the report. Training, selected-artifact and guard evidence is linked in the preceding addendum; final publication did not reopen model selection or change thresholds.

This closes the previously pending measured-comparison/report/video evidence for the supplementary experiment. It does not replace the existing FL-200 implementation or official video, certify real-world reliability, establish an isolated disconnected-network test, or resolve the umbrella four-partner eligibility requirement. Original audit findings remain above to preserve the corrective history.
