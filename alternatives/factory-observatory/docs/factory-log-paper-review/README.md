# Factory-log research: decisions and paper comparison

Updated 29 November 2026. Full-text reviews of all three log papers and the factory-synthesis follow-up are complete. A subsequent search examines naturally unstructured operational evidence. No new training has been submitted.

## Hard eligibility filter

The user explicitly excluded **LogTinyLLM** after its architecture review. The trained application must be a **generative small language model that Distil Labs supports**. A custom classification head, unsupported checkpoint, or mandatory training stage unavailable in Distil cannot be the implementation recipe. Generating a fixed label or JSON with a supported causal language model is eligible; replacing its generation head with a classifier is not our chosen approach.

Simulation-only papers may support how we generate and validate data. They do not need to train a language model themselves, but they must not be presented as evidence of Distil compatibility or generative-model performance.

## Comparison and recommendation

| Paper | Disposition | Reason |
|---|---|---|
| Windows event-log analysis | Closest workflow precedent; retain with caveats | Synthetic supervision and LoRA on generative models. Weak ground truth, asymmetric pre-detection, incomplete testing and ambiguous model identity prevent treating it as a clean benchmark. |
| LogReasoner | Supporting generative-method reference | Useful structured supervision, but multi-stage training, incomplete released evaluation, and overlapping released examples limit reproducibility. No verified importable specialist checkpoint. |
| LogTinyLLM | **Excluded from active selection by user** | Uses a binary classification head; its reported models are absent from Distil's current catalog. Keep the audit as a record of why it was rejected. |

Read the detailed evidence: [Windows review](windows-event-log-review.md), [LogReasoner review](logreasoner-review.md), [LogTinyLLM rejection review](logtinyllm-review.md). All three original PDFs and extracted agent-readable text are preserved in this directory; each review records provenance.

No reviewed paper supplies the entire required source competence → realistic shift → Distil adaptation → independent recovery experiment. Borrow the Windows workflow's synthetic-supervision idea, use contextual generative outputs informed by LogReasoner, and establish our own simulator truth and separated evaluation. This is a new experiment, not a reproduction of any paper's results.

## Recommended model

Start with **`Qwen3-4B-Instruct-2507`**, the catalog base previously trained successfully in our industrial-QA pilot. Do not reuse that QA adapter as a supposed log specialist. This recommendation minimizes platform uncertainty and keeps the model at 4B; it does not assert that the model already handles factory logs well.

The exact model is in [Distil's catalog](https://www.distillabs.ai/docs/reference/supported-models/) and its [official model card](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507) describes a generative instruction model with Apache 2.0 weights. Distil documents [export and local serving](https://www.distillabs.ai/docs/deployment/local-deployment/). Actual demo-machine serving remains to be tested.

This is an explicit model substitution. The Windows paper's Gemma 3 4B is only a family/size match to supported `gemma-3-4b-it`, with no exact author checkpoint identified. LogReasoner's Llama 3.1 8B Instruct is an exact supported starting-model family/version but increases model size and does not remove the paper's training/evaluation limitations. Neither paper obliges us to copy its model. Distil currently recommends newer Qwen3.5 defaults; retaining our already exercised Qwen3 model here is a project-specific simplicity choice, not a claim that it is universally better.

Use Distil's supported generative question-answering interface with a compact condition/evidence JSON output, and supported LoRA/QLoRA supervised tuning. A public third-party adapter is not a documented training input. No local pre-training rehearsal, custom classifier head, DPO or reinforcement phase is required by this proposed implementation.

## Factory and next step

The [factory simulation plan](factory-simulation-plan.md) maps a bottle-packaging cell: infeed → filling → capping → inspection/reject → outfeed. It specifies observable conditions, concrete training/development examples, simulator-owned truth, a realistic retrofit shift, independent scenario splits, proposed verdict criteria and a demo interface built before model integration.

The [factory-synthesis review](synthetic-factory-methodology.md) selects [HSU TwinFlow](https://drops.dagstuhl.de/entities/document/10.4230/OASIcs.DX.2026.7) as the closest paper precedent: controlled production-line simulation, fault/recovery interventions and separate scenario artifacts. HAI-CPPS's current implementation adds useful separation of permitted observations from private oracle state. Neither supplies our generative text benchmark or validates our simulated machinery. Their role is data-generation methodology, while the Windows paper's role is synthetic-supervision motivation.

Next build an auditable miniature simulator before bulk text generation: two scenario families per proposed label, with early, decisive and recovery cutoffs. Verify conservation, legal transitions, observations, labels and counterexamples; then scale and split by scenario family. Do not claim real-factory validation or use a teacher's generated diagnosis as independent test truth. The subsequent unstructured-evidence search will inform whether authentic operational language is a stronger task fit than simply verbalizing numeric signals.
