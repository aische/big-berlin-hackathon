# Launcher verification

Verified on 29 November 2026 without restarting the active 4B/0.6B runtimes or application API. This note covers the v3 launcher and documentation; it is not a model-performance report.

| Check | Result |
| --- | --- |
| `python3 run_demo.py --help` | Passed; explicit base-only, model/adapter paths, model/API ports and optional publication verification are documented. |
| `python3 run_demo.py --self-test` | Passed: three focused identity/selection tests with multiple rejection cases. |
| Runtime identity checks | Tests accept the expected base/adapter and reject wrong model path, alias, adapter path/id, unexpected loaded adapter in base-only mode, and unsupported identity schema. |
| API reuse receipt | Tests reject a missing receipt, wrong runtime URL, stale PID and changed process start time. |
| Frozen selection | Tests bind dataset, policy, prompt and both model-file hashes; changed prompt/adapter is rejected. |
| Ownership and cleanup | Code starts only local child processes, passes `FACTORY_MODEL_URL`, and terminates only its recorded children on Ctrl-C, SIGTERM or startup failure. Reused processes are never killed. |
| Frozen experiment files | No changes made to `server.py`, `evaluate.py`, simulator data, task prompt, policy or their tests during this launcher task. |

Full child-process startup/shutdown and API receipt reuse have not been integration-tested in this task because the owner has active development evaluations on ports 8081/8082 and a manually started API. After those sessions are safely released, the owner can launch on free ports, check the UI, invoke the same command a second time to verify safe reuse, and stop the first launcher with Ctrl-C. A manually started API without a matching receipt must be refused; choosing a fresh `--port` is the supported alternative.

Default selected-model launch intentionally remains unavailable until `selection.json` is frozen with absolute base/adapter paths and matching hashes. `--require-publication` additionally requires complete, publishable four-cell results. No final scores or improvement claims are inferred from these launcher checks.

The README records that v3 corrects the rendering of the existing physical holdout, preserves the incomplete old run as a sealed pilot, and uses separate simulator-grounded teacher-labeling inputs. It gives pinned download provenance, explicit 4B/0.6B commands and the offline boundary: no internet is needed after dependencies and artifacts have been downloaded.

## Ready-source checkpoint

Before the 29 November commute checkpoint, the root agent ran all 66 simulator, expansion, API, evaluator, selection, teacher-filter and comparison-helper tests successfully, plus the three launcher identity tests. The frontend TypeScript check and production build passed. Vite reports a bundle-size advisory for the locally bundled Three.js application; this is not a build failure.

The browser was exercised with the running v3 API: continuous playback and replay, station inspection, evidence, training-data and pending-results views. Both base candidates completed their 120-view local development evaluations without runtime errors. Tuned development inference, final selection, the untouched final comparison, and the selected-model launcher integration remain pending. The screenshot in this directory is an actual local preview, not evidence of a trained-model result.
