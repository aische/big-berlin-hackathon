# Runtime verification

Verified 29 November 2026 against the actual local application, not just static files.

- Frontend production build passes. Three.js is bundled locally; only a nonblocking chunk-size warning remains.
- Parent opened the application in the in-app browser and inspected its rendered factory.
- Machine selection filters the event stream and displays the selected machine's current reading.
- Source/retrofit switching preserves the physical run family and changes the actual rendered evidence.
- Pause works; replay loops after the cutoff. Final build exposes its loop control and calls the scene observation playback.
- A real base-model comparison returned a label in the UI. On the inspected development recovery example it was wrong; this was retained as a real error. Tuned inference correctly reported the missing adapter rather than substituting a label.
- Dataset tab shows the exact input text. Final-test inputs are absent from the interactive state before completion.
- Evaluation tab shows pending results without invented scores.
- HTTP checks: app/state/development export return 200; sealed final export returns 409; unknown route returns 404; malformed request shape returns 400.
- All 28 simulator, model-input-boundary, and evaluation tests pass.
- One-command launcher successfully recognizes and reuses the running local services.

`factory-preview.png` records the revised scene. Animation trajectories additionally have a builder-reported audit of all 1,800 episodes and 36,682 queue snapshots.

Pending: final-build cutoff-comparison interaction, loaded adapter response, complete final evaluation and result display. This file must be updated when those checks finish.
