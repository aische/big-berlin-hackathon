# Evaluated fine-tuning for manufacturing and related logs

Reviewed 2026-11-28. User scope: streaming manufacturing issue classification and Wi-Fi/security log categorization, using public data. This note covers manufacturing and a transferable log baseline; see [security evidence](wifi-security-finetuning-evidence.md). Reported metrics below belong to the source authors and were not reproduced here. Different datasets, labels, splits, and metrics are not a common leaderboard.

## 1. MaintIE: strongest reproducible maintenance-text research package

MaintIE (LREC-COLING 2024) provides maintenance-work-order text, entity/relation annotations, model code, training configurations, and evaluation results under MIT. It is extraction from short human-written maintenance records, not live machine-event classification. [Original repository](https://github.com/nlp-tlp/maintie), [paper](https://aclanthology.org/2024.lrec-main.954/)

The authors fine-tune SpERT and REBEL directly and sequentially (coarse annotations followed by fine annotations). The SpERT configuration initializes `bert-base-cased`. Published five-category SpERT NER results include micro-F1 **87.39%** and macro-F1 **88.76%**; the test set contains **108 randomly sampled texts**. These are entity-span/type scores, not whole-log fault classification accuracy. [Training methods](https://github.com/nlp-tlp/maintie/blob/main/MODELS.md), [initialization config](https://raw.githubusercontent.com/nlp-tlp/maintie/main/models/spert/configs/maintie_g_1_train.conf), [results](https://github.com/nlp-tlp/maintie/blob/main/RESULTS.md)

**Build on:** public annotations, preprocessing, splits, and exact extraction scorers. For Distil, train a supported student to emit equivalent structured labels; SpERT/REBEL are not listed Distil students. Released task checkpoint binaries were not verified; the author documentation includes reproduction steps.

## 2. Maintenance-work-order-triage-13M: close community prototype, weaker validation

A community HF model card describes a fully fine-tuned ELECTRA-small encoder distilled from DeBERTa, predicting priority and maintenance team. It reports **0.8486 priority macro-F1**, **0.8219 routing macro-F1**, and approximately **6.5 ms CPU inference** on 1,500 held-out real texts. The latency is author-reported, not a hardware guarantee. [Model card](https://huggingface.co/karthe05/maintenance-work-order-triage-13M)

The underlying texts come from MaintNorm/MaintIE; training also uses synthetic factory examples. Labels were assigned by AI passes and rule adjudication, with **no human domain-expert review**. This measures agreement with that labeling scheme, not validated operational decisions. The card links a dataset and custom inference loader, but direct file-tree/data access failed during this review, so downloadable completeness and the derivative model's license were not verified. Not a confirmed Distil student. [Indexed README and evaluation](https://huggingface.co/karthe05/maintenance-work-order-triage-13M/blob/main/README.md?code=true)

**Build on:** a concrete proposed routing taxonomy and a tiny-model baseline to investigate, after checking artifacts and labeling quality. Do not choose this as the sole dependency until access is confirmed.

## 3. LoRA-tuned Llama-3.2-3B for bearing diagnosis

The author implementation transforms vibration measurements into 21 features, retrieves examples, and fine-tunes Llama-3.2-3B for structured fault reports. CWRU in-distribution macro-F1 is **78.45%**, compared with **93.15% for SVM** and **91.21% for Random Forest** on the same features/splits. Paderborn adaptation yields **77.33%**, versus Random Forest **80.39%**. That split is recording-disjoint but not bearing-disjoint. [Code, results, and limitations](https://github.com/joachimdanbe/bearing-fault-diagnosis-llm_LoRA_RAG), [paper](https://doi.org/10.1016/j.mlwa.2026.101057)

**Build on:** feature extraction, structured input format, training recipe, and comparative evaluation. Data are sensor windows rather than machine text logs; checkpoint release was not verified. The exact Llama-3.2-3B-Instruct base is Distil-supported, but importing this author's adapter is not established. A Distil run would reproduce/adapt the task, not automatically reproduce the paper pipeline.

## 4. LogLLM: closest reusable sequence-log baseline

The official repository combines BERT message embeddings with Llama-3-8B and publishes fine-tuning/evaluation code plus dataset-specific trained artifacts. Reported anomaly-detection F1: **0.997 HDFS**, **0.916 BGL**, **0.958 Liberty**, **0.966 Thunderbird**. [Official repository](https://github.com/guanwei49/LogLLM), [paper](https://arxiv.org/abs/2411.08561)

**Build on:** log-window preparation, binary anomaly labels, and eval scripts. These are IT-system benchmarks, not Wi-Fi attack labels or manufacturing fault categories. The BERT/projector/Llama architecture is not a standard Distil student. Switching to a supported Qwen classifier is a new adaptation to evaluate. Binary anomaly detection does not establish specific issue categorization or streaming latency.

## 5. Actual industrial logs: relevant evidence, incomplete public data

An APSEC study evaluates models on factory assembly (FALL), process-industry (PIMS), and SCADA logs. SemiRALD reports F1 **0.920, 0.921, 0.912** respectively. These are trained anomaly-detection systems, not evidence of a drop-in fine-tuned chat SLM. [Author-hosted paper, Table IV](https://dna.cs.cityu.edu.hk/paper/APSEC_APSEC66846.2025.00054.pdf)

The associated repository releases implementation materials and **representative anonymized samples**, not a verified full public release of those industrial evaluation datasets. Therefore it is useful for input examples and methods, but not yet a complete public-data bootstrap package. [Repository](https://github.com/log-detection/industrial_logs)

## Recommended path

For maintenance text, reuse MaintIE's real annotations and establish an extraction or classification task whose labels actually exist in the data. For automatic machine-event streams, establish the public dataset first; do not describe maintenance work orders or generic IT logs as factory telemetry.

For either product, preserve input modality, complete sessions/recordings, and time in the split. Compare a simple classifier/rules baseline with the untuned and tuned student on the same frozen test set. Report per-class precision/recall, macro-F1, false alerts, and measured arrival-to-decision p95 latency including window accumulation. Offline test F1 does not validate a real-time deadline.

Distil compatibility must be checked separately from artifact availability. Its student catalog rejects out-of-catalog names; BERT/ELECTRA research models can be external baselines while a supported small Qwen/Llama model learns the same labels. [Current Distil catalog](https://www.distillabs.ai/docs/reference/supported-models/)
