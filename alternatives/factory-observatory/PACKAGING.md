# Relationship to the submitted project

The submitted project is FL-200 at repository `main`, preserved from commit `43b69c0` with its [official YouTube recording](https://www.youtube.com/watch?v=QsdodALvFpA).

Factory Observatory is supplementary work in `alternatives/factory-observatory/`. It contains an interactive Three.js factory visualization and an additional, independently documented fine-tuning experiment. Its six-label simulator task, datasets, Qwen3 students, metrics and video are separate from FL-200. Scores from the two projects are not directly comparable, and this UI is not a replacement frontend for FL-200's different output schema.

The addition was prepared on an isolated branch starting from the submitted main revision, then added to `main` at the user’s request. Existing application, simulator, model deployment and evaluation files remain untouched. The root README retains its complete original content and appends only a supplementary link and factory-animation screenshot. All other additions are inside this directory.

The experiment was evaluated in the original research workspace while this clean package was assembled. Frozen inference code and benchmark definitions were copied without changes. Regenerating data from this directory reproduced the exact original benchmark manifest. Model weights, account credentials, private runtime receipts and raw held-out predictions are excluded; published aggregate results, artifact fingerprints and training provenance are included.

Run setup commands from this directory, not the repository root. The visual preview can be reproduced from source; live trained-model inference additionally requires the recorded base model, Distil-exported adapter and local selection receipts described in the experiment README.
