# Smart-factory SLM research

Research date: 2026-11-28. Primary-source review; no models were downloaded or benchmarked. Recommendations below are design judgments, not measured project results.

## Recommendation

For a fine-tuning hackathon, start with a local maintenance-triage model: technician note + recent alarm context → component, observed symptom, candidate fault category, evidence spans, and an approved next-check identifier. This makes the benefit of adapting to factory abbreviations, equipment names, and label conventions measurable.

For the original goal of predicting failures before they happen, use a numerical or event-sequence prediction model plus an SLM that interprets its results and retrieves relevant maintenance procedures. Compare the hybrid with an SLM-only approach rather than assuming the language model should perform all tasks.

The distinction matters:

- **Detection:** Is this observation abnormal now?
- **Diagnosis:** Which fault best explains it?
- **Prognosis:** Will a failure happen within a specified future horizon, or how much useful life remains?
- **Action recommendation:** What check or procedure is appropriate given the current evidence?

Success on one is not evidence of success on the others. “Prediction” in a paper title can mean predicting a corrective-action text from an already reported problem.

## Closest papers and reusable artifacts

| Resource | What it establishes | Bootstrap status and limits |
|---|---|---|
| [Predicting Maintenance Actions from Historical Logs using Domain-Specific LLMs, PHM 2025](https://papers.phmsociety.org/index.php/phmap/article/download/4652/phmap_25_4652) | Full-parameter fine-tuning of Llama-3.2-3B, Gemma-3-4B, and Phi-4-mini for problem-to-action text generation using MaintNet aviation logs. | Strong task precedent with open-weight base models and an identified dataset. I did not verify released fine-tuned checkpoints. Evaluation uses text similarity; it does not establish advance failure prediction or operational correctness. |
| [LogFormer, AAAI 2024](https://arxiv.org/abs/2401.04749), [author code](https://github.com/HC-Guo/LogFormer) | Source-domain pretraining followed by adapter tuning for target-domain log anomaly detection. | Particularly relevant to adapting a log model per installation. This is a specialized Transformer, not a chat SLM. Code is visible; a downloadable trained checkpoint and explicit repository license were not verified. Evaluation concerns IT logs. |
| [LogLLM](https://arxiv.org/abs/2411.08561), [official implementation](https://github.com/guanwei49/LogLLM) | BERT encodes log messages; a projector feeds Llama for sequence anomaly classification. | Repository documents fine-tuned artifacts for HDFS, BGL, Liberty, and Thunderbird, with an MIT code license. Base-model terms still apply. Uses Llama-3-8B, larger than a 1–4B SLM target. These are software-system logs, not factory failure trajectories. |
| [RAG-augmented LoRA fine-tuned LLM for structured bearing fault diagnosis, 2026](https://doi.org/10.1016/j.mlwa.2026.101057), [author code](https://github.com/joachimdanbe/bearing-fault-diagnosis-llm_LoRA_RAG) | Vibration features rendered as text, retrieved examples, and LoRA-tuned Llama-3.2-3B generate fault reports. | Code is available; released trained weights were not verified. The author reports stronger classification from conventional baselines, sensitivity to training seed, and no expert validation of advice. Useful architecture precedent, not proof of failure forecasting. |
| [emsLLM-4B model card](https://huggingface.co/PEGAAICC/emsLLM-4B), [weight listing](https://huggingface.co/PEGAAICC/emsLLM-4B/tree/main) | Qwen3-4B adapted to equipment manuals, troubleshooting, and maintenance procedures. | Closest published domain-specific SLM checkpoint found: merged weights are listed, Apache-2.0 is declared, and access is gated. Publisher evaluation uses an LLM judge. Independent predictive-maintenance validation and a corresponding peer-reviewed paper were not verified. |
| [Internalizing Tool Knowledge in Small Language Models via QLoRA Fine-Tuning, 2026 preprint](https://arxiv.org/abs/2605.17774) | Fine-tunes Gemma 4 E4B and Qwen3-4B on about 1,700 industrial tool-use examples from AssetOpsBench. | Alternative project: convert a maintenance question into a structured diagnostic tool plan. A fixed tool catalog and planning evaluation are central; this does not demonstrate successful physical maintenance or advance prediction. Released fine-tuned checkpoints were not verified. |

“Public paper,” “public code,” and “released trained weights” are distinct. A model card's license declaration does not remove a download gate. None of the resources reviewed establishes a universal SLM that can predict arbitrary factory failures from arbitrary raw logs.

## Proposed architecture

```mermaid
flowchart LR
    A[Sensor and machine event history] --> B[Features and time windows]
    B --> C[Fault or future-risk model]
    C --> D[Fine-tuned local SLM]
    E[Technician notes and alarm context] --> D
    F[Retrieved manuals and past cases] --> D
    D --> G[Evidence, fault hypothesis, next check]
```

Use fine-tuning for task behavior, factory terminology, structured outputs, and mapping observations into an established fault taxonomy. Retrieve versioned manuals, equipment limits, and approved procedures so they can change without retraining.

For numerical prediction, establish simple feature-based classifiers/regressors before testing pretrained time-series models. Forecasting ordinary sensor values does not automatically provide a calibrated probability of failure. See the companion [data and time-series model research](smart-factory-bootstrap-data.md).

## Experiment design

1. Choose one asset family and one target. For prognosis, define the future horizon and minimum useful warning lead time before training.
2. Construct inputs using information available at the prediction timestamp only. Repair notes written after failure must not enter pre-failure inputs.
3. Split by machine or failure episode and time before creating overlapping windows. Keep near-duplicate notes and windows from the same recording together.
4. Compare a simple baseline, the untuned small model, and its tuned version on the same held-out examples. For a hybrid, hold the predictor and retrieval corpus fixed when measuring the SLM contribution.
5. For triage, measure field extraction, fault-category macro-F1, evidence accuracy, valid output rate, and next-check correctness. For prognosis, measure event-level recall at a false-alarm budget, warning lead time, and probability calibration. Text-similarity scores alone are insufficient.
6. Demonstrate local inference latency and memory on the actual target laptop. Do not equate published GPU speed with laptop speed.

Synthetic examples can teach abbreviations, output format, and procedure selection. They cannot establish that a proposed pattern precedes real-world failure. A simulation-based demonstration should state its scope.

## Alternative project scopes

| Candidate | Why choose it | Main dependency |
|---|---|---|
| Maintenance-note extraction and triage | Clear supervised task and visible fine-tuning improvement; my first choice for a short hackathon | Notes plus a labeled component/fault taxonomy |
| Diagnostic tool planner | Observable plan structure and argument correctness; direct SLM fine-tuning precedent above | Fixed tool catalog and executable or simulated workflows |
| Alarm correlation and incident grouping | Closely matches the user's event-log idea | Timestamped alarms with incident grouping labels |
| Bearing early-warning assistant | Closest to the original predictive-maintenance vision | Run-to-failure sensor histories and a defensible warning target |

These rankings are project recommendations. They are not a claim that the cited studies compared these four products.
