# Factory Observatory

A local Vite + TypeScript + Three.js interface for the deterministic factory diagnostics experiment.

## Start

Use the corrected [v3 experiment](../../experiments/factory-diagnostics-v3/README.md). Generate its local data with `python3 experiments/factory-diagnostics-v3/prepare.py` from the `alternatives/factory-observatory` project root, then start `python3 experiments/factory-diagnostics-v3/server.py` on port 8787. From this app directory, run:

```sh
npm ci
npm run dev
```

Open http://127.0.0.1:3000. Vite proxies `/api` to the local backend. `npm run build` type-checks and emits `dist/`; the backend can also serve this production build directly.

All scene assets are procedural geometry; Three.js is bundled locally. No CDN, remote fonts, hosted inference, or external graphics are required at runtime.

## Interaction and provenance

- Simulation: select a development run and source/retrofit profile; play, pause, replay, toggle automatic looping, scrub to cutoff, adjust speed, orbit/zoom, and click a station to filter events and inspect its latest telemetry.
- Bottle identities and station queues are reconstructed from observable arrival, transfer, trigger, and exit IDs. Recorded snapshots interpolate continuously across station boundaries; unchanged queues remain held. Per-station queue counts were checked against all 1,800 episodes / 36,682 frames. Capper and inspection motion follows the active observation. The scene is explicitly simulated; the stylized geometry does not imply real equipment dimensions.
- Evidence feed: timestamped playback events and grounded maintenance notes at or before the observation cutoff. The exact frozen model input is available in Dataset; the model receives its fixed causal window even if playback is earlier.
- Ground truth stays hidden until explicitly revealed. Comparison disables automatic looping and advances playback to the exact input cutoff. Inference always calls `/api/predict`; failures are shown and never replaced with oracle labels.
- Dataset: authoritative backend split counts, paired site windows, downloadable partitions, provenance, and exact model input. Only backend-exposed episodes can be selected interactively. Generated views are distinguished from the selected SFT training export; final-test export is disabled while sealed.
- Evaluation: base/tuned × source/retrofit accuracy, macro F1, validity, sample count, gates, and limitations. Missing metrics display as pending. Final metrics and decision gates are hidden unless evaluation status is complete. Teacher comparison additionally requires a completed teacher benchmark explicitly marked as the test split; development teacher scores never appear beside final-test student scores.
- Model captions follow backend metadata; student identity remains selection pending until selected_model is provided. Frozen seed export rows are separate from audited teacher_accepted_rows and training_rows in training status.
- Model status: live training/runtime metadata, recorded spend, and the real job dashboard link when provided.

## Checks

`npm run build` is the required static check. Browser QA should cover initial scene render, playback and timeline, machine filtering, profile/run selection, dataset/evaluation tabs, status dialog, downloads, and actual base/tuned inference with the local backend. WebGL failures show an explicit fallback while dataset and evaluation remain accessible.
