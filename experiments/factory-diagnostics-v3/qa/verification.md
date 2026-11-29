# Launcher verification

Verified on 29 November 2026. Unit checks required no runtime restarts; the subsequent integration check used only authorized temporary ports 8083 and 8788. This note covers the v3 launcher and documentation; it is not a model-performance report.

| Check | Result |
| --- | --- |
| `python3 run_demo.py --help` | Passed; explicit base-only, model/adapter paths, model/API ports and optional publication verification are documented. |
| `python3 run_demo.py --self-test` | Passed: three focused identity/selection tests with multiple rejection cases. |
| Runtime identity checks | Tests accept the expected base/adapter and reject wrong model path, alias, adapter path/id, unexpected loaded adapter in base-only mode, and unsupported identity schema. |
| API reuse receipt | Tests reject a missing receipt, wrong runtime URL, stale PID and changed process start time. |
| Frozen selection | Tests bind dataset, policy, prompt and both model-file hashes; changed prompt/adapter is rejected. |
| Ownership and cleanup | Code starts only local child processes, passes `FACTORY_MODEL_URL`, and terminates only its recorded children on Ctrl-C, SIGTERM or startup failure. Reused processes are never killed. |
| Frozen experiment files | No changes made to `server.py`, `evaluate.py`, simulator data, task prompt, policy or their tests during this launcher task. |

## Live base-only integration

Ran from `experiments/factory-diagnostics-v3`:

```sh
python3 run_demo.py --base-only --base-path deployment/Qwen3-0.6B-Q8_0.gguf --model-port 8083 --port 8788
```

| Live check | Observed result |
| --- | --- |
| Model identity | `/props` reported alias `factory-qwen`, the requested absolute v3 `Qwen3-0.6B-Q8_0.gguf` path, and runtime build `b12110-cd959bae9`; `/lora-adapters` returned `[]`. |
| API identity | `/api/state` reported dataset `factory-v3` with 120 development views. The downloaded manifest's SHA256 matched local `data/manifest.json`; the API receipt bound model URL `http://127.0.0.1:8083`. |
| Actual inference | `/api/predict` for development view `dev-0000-source`, model `base`, returned live output `insufficient_evidence`, valid `true`, latency 488 ms. This checks the request path, not model quality. |
| Second launch | The same command exited 0 after reporting verified existing-server reuse. Both original listeners remained healthy, with unchanged PIDs 58453 (model) and 58462 (API). |
| Owning launcher shutdown | Ctrl-C exited 0. Both ports were closed, both child PIDs had exited, and `runtime/api-8788.identity.json` was removed. |

No launcher fix was needed. No final outcomes were inspected, no frozen experiment files were changed, and no temporary server remains running. A manually started API without a matching receipt is refused; choosing a fresh `--port` is the supported alternative. Selected-model launch was subsequently confirmed, as recorded below.

Selected-model launch requires frozen `selection.json` with absolute base/adapter paths and matching hashes. `--require-publication` additionally requires complete, publishable four-cell results. No final scores or improvement claims are inferred from these launcher checks.

The README records that v3 corrects the rendering of the existing physical holdout, preserves the incomplete old run as a sealed pilot, and uses separate simulator-grounded teacher-labeling inputs. It gives pinned download provenance, explicit 4B/0.6B commands and the offline boundary: no internet is needed after dependencies and artifacts have been downloaded.

## Ready-source checkpoint

Before the 29 November commute checkpoint, the root agent ran all 66 simulator, expansion, API, evaluator, selection, teacher-filter and comparison-helper tests successfully, plus the three launcher identity tests. The frontend TypeScript check and production build passed. Vite reports a bundle-size advisory for the locally bundled Three.js application; this is not a build failure.

The browser was exercised with the running v3 API: continuous playback and replay, station inspection, evidence, training-data and pending-results views. Both base candidates completed their 120-view local development evaluations without runtime errors. At that checkpoint, tuned development inference, final selection, the final comparison, and selected-model launcher integration were pending. The subsequent selection and launcher checks are recorded below; the final comparison remains pending at this packaging review. The screenshot in this directory is an actual local preview, not evidence of a trained-model result.

## Pre-final deadline scope change

Before final inference, the user's less-than-30-minute deadline prompted a frozen balanced subset: 120 physical families (20 per class), both equipment views retained, 240 views per model. `evaluation-plan.json` declares the deterministic family selection and binds the full benchmark manifest; its canonical JSON SHA256 is `aef7ecb631a411af2158709b4a9a71222ea12cf23badf76929b3af9a2a0588c3`. The model selection receipt embeds the plan and hash. This is a time-limited balanced subset, not a completed 480-view full test.

The evaluator, API publication gate, comparison helper and report writer were adapted before final predictions. All 48 existing tests across those modules passed. Additional synthetic checks passed for exact ordered 240-view coverage, 120-per-cell publication, rejection of incomplete coverage and altered plan hashes, a dynamic progress target, and planned-only final UI exposure. Final `--limit` remains forbidden. Teacher alignment retains the full `data/test.jsonl` hash while requiring predictions only for every planned observation. No final model outcomes were inspected for this change; existing development journals were preserved.


## Selected launch and packaging checkpoint

Development-only selection is frozen for `Qwen3-4B-Instruct-2507` (`qwen4b`). The root agent confirmed the selected-model launcher in session 23677, with inference on 8081 and the API on 8787. The launcher-owned API receipt records selected mode, the v3 server, model URL `http://127.0.0.1:8081`, and selection/base/adapter/manifest fingerprints. This confirms selected artifact wiring; it is not evidence of final performance.

The packaging review found no missing local Markdown links in this experiment's README or this note. The recorded training preview states 2,144 rows (720 simulator seeds plus 1,424 accepted teacher labels), matching the training lineage; its completed training status matches the stored platform receipt. The preview makes no final improvement claim. The final comparison remains pending until both model arms complete their planned 240 views. No partial final metrics or predictions were read during this review. The 48 consumer tests and focused plan gates above were run before final inference; frozen inference and evaluation files have not been changed during this packaging review.
