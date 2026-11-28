# Factory log anomaly detection: reusable research shortlist

Reviewed 2026-11-28. Scope: public factory/manufacturing simulations that emit logs, evaluated language-model anomaly detection, and factory-specific fine-tuning. This is source and artifact inspection; no simulator, training, or evaluation was executed. See [simulator evidence](factory-simulation-evidence.md) for additional executable systems.

## Decision

There is published precedent for language models detecting industrial-log anomalies and for fine-tuning a comparatively small generative model for industrial robot diagnostics. However, no verified package found in this review combines an open manufacturing simulator, fully public labeled event logs, released fine-tuned small-model weights, and a reproducible end-to-end evaluation. Treat the proposed combination as a new experiment with established components.

## Direct industrial evidence

- **Industrial log analysis revisited (2026):** evaluates SemiRALD, LogBERT and other models on factory assembly (FALL), process-industry (PIMS), and SCADA logs. SemiRALD reports F1 0.920, 0.921, and 0.912 respectively. The repository releases representative anonymized samples rather than the complete industrial datasets. This supports the industrial application but cannot supply the full public benchmark. [Paper](https://doi.org/10.1016/j.infsof.2026.108205), [materials](https://github.com/log-detection/industrial_logs).
- **SemiRALD (2025):** combines ChatGPT-assisted parsing with a RoBERTa/attention-BiLSTM detector and semi-supervised learning. Original evaluation uses HDFS/BGL; source code is linked by the authors. This is a hybrid language-model system, not a fine-tuned chat SLM acting alone. Public source availability does not establish an unrestricted license or a released classifier checkpoint. [Paper](https://www.sciencedirect.com/science/article/pii/S0950584925000825), [code](https://github.com/log-detection/SemiRALD).
- **ABB SysDiagBench (2024; workshop version 2025):** robot diagnostic logs and issue descriptions, with 2,585 cases. Mistral-Lite-7B QLoRA improves mean similarity score from 2.39 to 3.27; GPT-4 scores 2.52. This is judged root-cause-description similarity, not classification accuracy. Ten experts participated in a human study. Data are proprietary, and released task weights were not verified. Best direct rationale for specialized fine-tuning, not a downloadable bootstrap dataset. [Authors' paper](https://arxiv.org/html/2410.09084v1).

## Accessible generation and simulation

**Error Cascading Recognition** is a master's-project repository associated with Volkswagen PLC alarm analysis. Its public version generates synthetic alarm chains, repeated-device chatter, and separate ground truth. It uses temporal clustering plus BERT/TF-IDF text representations and clustering; it is not demonstrated generative-SLM fine-tuning. The indexed README declares MIT and documents generation/evaluation. Raw and rendered README versions differ, including performance claims; do not repeat the headline 91% improvement without reproducing a pinned version. Real plant data and production-trained models are excluded. A promising alarm-log generator and baseline, not a physics simulator or peer-reviewed end-to-end SLM benchmark. [Repository](https://github.com/khan07t/error-cascading-recognition), [raw README](https://raw.githubusercontent.com/khan07t/error-cascading-recognition/main/README.md).

**Smart Mixing Cell Simulator (smcsim)** models a flexible manufacturing cell. Public Python/SimPy code, configuration files and replication `.log` files are available. The README says logs contain meaningful simulation events and declares GPLv3. It supports custom configurations but describes the repository as under construction. No language-model anomaly benchmark was verified. This is the more literal factory-simulator option; anomaly-label derivation and model evaluation remain work. [Source and execution instructions](https://github.com/stefanomarrone/smcsim).

**Intel MiniFab LLM diagnostics (2026)** evaluates semiconductor simulation log-derived evidence across 42 perturbation scenarios and eight candidate causes. Claude Sonnet 4 achieves mean Recall@3 0.75 versus random expectation 0.375. The paper provides simulator specifications and an example prompt; no executable release or dataset was verified. It uses a proprietary large model without fine-tuning. Useful fault taxonomy and experiment design, not a ready SLM package. [Paper landing page](https://www.amazon.science/publications/llm-assisted-diagnostics-for-simulation-reality-discrepancies-in-manufacturing-systems), [full paper](https://cdn.amazon.science/e7/c1/3f8d39384a269caa7de4cce9898c/llm-simulation-diagnostics-manuscript.pdf).

## Model recipes for the initial detector

**RAPID (EAAI 2024)** uses a pretrained encoder and retrieval against known-normal logs without updating model weights. Official code uses BERT-base and supports RoBERTa/ELECTRA; evaluated on HDFS, BGL, Thunderbird. This is the closest precedent for starting without labeled faults. It still requires a normal reference collection and threshold decisions; training-free does not mean zero setup or established factory transfer. No explicit repository license was visible in the inspected root. [Paper](https://arxiv.org/abs/2311.05160), [official implementation](https://github.com/DSBA-Lab/RAPID).

**LogFiT** adapts pretrained language models to normal logs through self-supervised training; the 2024 journal version discusses RoBERTa/Longformer and masked sentence prediction. It provides fine-tuning precedent on IT logs, not manufacturing data. An official executable release was not verified; a third-party reproduction exists but was not validated. [2022 precursor](https://aclanthology.org/2022.alta-1.19/), [2024 DOI](https://doi.org/10.1109/TNSM.2024.3358730), [third-party reproduction](https://github.com/oussamadjelloul/log-fit).

LogLLM remains a separate alternative with published training/evaluation artifacts, but its BERT/projector/Llama-3-8B architecture is heavier and not a standard Distil student. [Existing detailed assessment](manufacturing-log-finetuning-evidence.md).

## Relevant alternatives that change the modality

**FactoryNet** provides real and synthetic industrial robot/machining time series, fault annotations, experiment code, and a Hugging Face dataset. Its paper reports 27 anomaly types. This is numerical telemetry, not textual event logs; published baselines are not SLM classifiers. The HF viewer reports a mixed-schema cast error, so use explicit files/subsets rather than assuming a single default dataset load succeeds. [Paper](https://arxiv.org/html/2605.09081v1), [code](https://github.com/factorynet0/FactoryNet), [data](https://huggingface.co/datasets/factorynet/factorynet).

**Forgis/Gemma** is a published product case study describing a proprietary telemetry world model feeding customized Gemma 3n E4B models, including machine-specific tuning. This is commercial precedent for a hybrid architecture, not an open reproduction package or independent benchmark. Do not transfer its deployment claims to a raw-log-only SLM. [Google case study](https://deepmind.google/models/gemma/gemmaverse/forgis/).

## Proposed repurposing, not a published result

1. Pick the synthetic PLC alarm generator for a fast text-log prototype, or a manufacturing simulator for stronger process realism. Verify its pinned package and license before implementation.
2. Establish a normal-log reference detector and simple temporal/text baselines. Reproduce a public IT-log model benchmark separately if needed to validate the model pipeline.
3. Train a supported Distil student on short event windows with simulator-derived incident labels. Keep the hidden cause labels out of input events. Use factory-specific layouts, operating modes, message vocabularies and fault combinations to define specialization.
4. Hold out complete simulation runs and seeds; include normal mode changes and faults not represented in training. Compare the base and fine-tuned student on identical tests, including false alerts and end-to-end latency.

BERT/RoBERTa methods and custom published checkpoints are not automatically supported by Distil. Adapting their task to a supported Qwen/Llama student is a new model experiment. [Supported catalog](https://www.distillabs.ai/docs/reference/supported-models/).

The supportable project claim is: adapt established language-model log analysis to an open factory simulation, and measure the benefit of site-specific training. Existing papers do not remove the need to measure that last step.
