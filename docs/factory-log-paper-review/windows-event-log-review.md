# Windows event-log paper: full-text audit and factory adaptation

Reviewed 2026-11-29. **Verdict: useful conceptual precedent, weak experimental template, and not a verified reusable specialist checkpoint.** Build a fresh, supported generative student on simulator-grounded factory incidents. Do not present this as reproduction of the paper's exact model or as evidence that small models generally outperform larger models.

Source: Siraaj Akhtar, Saad Khan and Simon Parkinson, *Fine-Tuning Small Language Models for Solution-Oriented Windows Event Log Analysis*, arXiv:2605.06330v1, 7 May 2026. Read the full text, §§1–7, all tables, references, and the pipeline figures; visually checked PDF pages 7, 10 and 27. [Versioned HTML](https://arxiv.org/html/2605.06330v1), [versioned PDF](https://arxiv.org/pdf/2605.06330v1), [metadata/license](https://arxiv.org/abs/2605.06330v1).

## Compact paper evidence ledger

- **Generation (§4):** Claude 3.7 Sonnet synthesizes and labels roughly 10,000 Windows logs, using real examples; JSONL instruction/input/output; correlated LogHub groups; diagnosis plus remediation. Prompt says 9,000. Reported generation: $23.02, 14 hours.
- **Training (§§3.3, 5.3–5.4):** A100 PCIe; LoRA; three epochs; batches 16 for small models, four for large, two for BLOOM 7B. Maximum lengths differ. Rank, alpha, dropout, target modules, learning rate, optimizer, seeds and exact checkpoints are unspecified.
- **Testing (§§3.5–3.6, 5.5):** seven machines × 2,857 logs; DepCOMM groups; SLM-only pre-detection; incremental response updates above seven logs; nine expert raters; no ground truth.
- **Results (§6, Tables 2–5):** Gemma 4B issue-identification rating 4.22/5 versus Mistral 7B 4.11/5; hallucination ratings 2.33 versus 1.78, lower better. Gemma training 53 minutes, testing 19 hours; test incomplete.
- **Limitations (§§6.2, 6.10–6.11):** experts did not review everything; fatigue acknowledged; pre-detector effect described as negligible without controlled ablation; incomplete Gemma run attributed to prolonged GPU operation without demonstrated diagnosis.

These are author-reported facts, not our measured results. [Methods and results](https://arxiv.org/html/2605.06330v1#S3).

## Checkpoint identity and Distil compatibility

| Paper label (§5.2) | Primary-source verification | Interpretation |
|---|---|---|
| Gemma 3 4B; later Gemma 4B | Google releases `google/gemma-3-4b-it`; Gemma 3 also distinguishes PT and IT. [Google model](https://huggingface.co/google/gemma-3-4b-it), [family card](https://gemma.ai/models/gemma-3/) | Family/size match is plausible; **the paper does not establish the `-it` checkpoint**, revision, or tokenizer. |
| Gemma 3 7B | Google's Gemma 3 family lists 270M, 1B, 4B, 12B and 27B, not 7B. [Family card](https://gemma.ai/models/gemma-3/) | Material naming inconsistency. Do not silently substitute a different Gemma generation or 12B model. |
| BLOOM 4B / 7B | Official public models include `bigscience/bloom-3b` (3,002,557,440 parameters) and `bigscience/bloom-7b1`. [3B card](https://huggingface.co/bigscience/bloom-3b), [7B1 card](https://huggingface.co/bigscience/bloom-7b1) | No exact paper mapping verified; 4B should not be treated as a verified official checkpoint. |
| BTLM 3B; elsewhere BTLM 4B | The original BTLM paper identifies `cerebras/btlm-3b-8k-base`, Apache 2.0. [BTLM authors](https://arxiv.org/abs/2309.11568) | Plausible referenced family, but no exact run provenance. |
| Mistral 7B | No repository ID, version or instruction/base designation supplied. [Paper §5.2](https://arxiv.org/html/2605.06330v1#S5.SS2) | Exact reproduction unresolved. |

Distil's current catalog includes `gemma-3-4b-it`, `Llama-3.1-8B-Instruct` and `Qwen3-4B-Instruct-2507`. It rejects names outside its catalog. Gemma supports ordinary text generation here; lack of tool-calling support does not prevent emitting diagnosis JSON. Using Gemma would be a documented supported starting point, not proof of the paper's exact starting weights. The catalog also states proprietary models are for teacher evaluation, with open-weight teachers used for distillation: do not automatically copy the paper's Claude synthetic-teacher choice into a current Distil training plan. [Supported models](https://www.distillabs.ai/docs/reference/supported-models/).

Distil documents downloading its trained LoRA adapter and serving it with the matching base through vLLM; its base-name mapping confirms `gemma-3-4b-it` → `google/gemma-3-4b-it`. This establishes an export/local-inference route. It does **not** establish arbitrary third-party adapter import or continued training from the paper's model. [Local deployment](https://www.distillabs.ai/docs/deployment/local-deployment/).

## Assets and licenses

- **Original and readable copy preserved:** `windows-event-log.pdf` and `windows-event-log.txt` alongside this note. The article is CC BY 4.0; the text file is a pypdf extraction with page markers, not an authored revision. Attribution and source are above. Article licensing must not be assumed to cover external data or model weights. [Article license link](https://arxiv.org/abs/2605.06330v1).
- **Supplement checked directly:** the linked public Drive folder lists nine named expert-response PDFs and `Summary Of All Responses.pdf`. No training data, full prediction corpus, code or trained adapter was visible in that folder. This is an inspected release boundary, not proof that no unpublished assets exist. [Author-linked supplement](https://drive.google.com/drive/folders/1Xbp5DDlFcBSEThpnRAf7_SC2ZI4g_93h?usp=sharing).
- **Test dataset:** the cited Kaggle page is public, but its public API metadata returns `licenseName: "Unknown"`. Availability is not a reusable-data license. [Dataset](https://www.kaggle.com/datasets/mehulkatara/windows-event-log), [public metadata API](https://www.kaggle.com/api/v1/datasets/list?search=windows-event-log). The paper's synthetic-data release/license was not verified.
- **Potential base:** Google's Hugging Face repository labels its license `gemma` and requires accepting Google's terms for file access. Do not describe those weights as CC BY. [Google model access conditions](https://huggingface.co/google/gemma-3-4b-it).

## What the evidence can establish

Our assessment: these results support investigating compact generative log diagnosis, but do not isolate model size, the benefit of fine-tuning, or robustness under configuration shift. The evidence ledger implies several specific problems:

1. **The compared systems differ.** An SLM-only detector can provide information unavailable to the larger models. A qualitative claim of small impact cannot replace paired detector-on/off measurements. Different context handling, batch sizes, unresolved model versions and possible chat-template differences also obstruct a causal size comparison.
2. **Expert ratings are not fault accuracy.** A 4.22/5 judgment is neither 84.4% incident accuracy nor macro-F1. There is no incident-level ground-truth denominator, confidence interval or blind paired comparison suitable for the hackathon's degradation/recovery claim. Nine raters do not turn thousands of correlated logs into independent trials.
3. **Separate corpora are helpful, but split rigor is unresolved.** Training on generated material and testing on a different real dataset does not by itself establish decontamination. We need provenance for teacher examples, deduplication, incident boundaries, group sizes, sampling method, train/validation separation and complete model-specific evaluation coverage.
4. **Timing is not a portable deployment benchmark.** Total runtime depends on processed coverage, output length, batching and repeated chunk updates. An incomplete best-model run cannot support a clean throughput comparison. There is no matched full-fine-tuning control establishing the claimed LoRA speedup or unchanged accuracy. Local latency and memory need measurement on the actual demo hardware.
5. **There is no demonstrated shift/recovery experiment.** We must measure source capability first, specify an independently motivated target configuration, freeze target incidents, then test adaptation. Published qualitative superiority cannot supply any of those measurements.

These are reviewer inferences and reproduction requirements, not additional author claims. The record supporting them is [§§3–6](https://arxiv.org/html/2605.06330v1#S3).

## Exact adaptation proposed for this hackathon

The following is a new experimental design, not a paper result.

**Task contract.** Feed a bounded, timestamped factory log window plus the configuration that would actually be available to an operator. Generate `{fault_class, evidence_event_ids, explanation}` with a fixed class vocabulary, including `normal` and `insufficient_evidence`. Evidence IDs must refer to supplied events. A short explanation justifies the class using those observations; optional remediation is separately evaluated and never executed automatically.

**Ground truth before prose.** Use a simulator to choose latent physical/system faults, machine state, operating regime and event sequence. Derive labels and acceptable supporting event sets from simulator state. An open-weight teacher may vary surface wording and write explanations conditioned on those facts; validate every referenced event and numerical claim. Include normal high-load operation, unrelated alarms, delayed events, missing telemetry and ambiguous cases. This prevents the teacher's unsupported diagnosis from becoming both training target and evaluation truth.

**Source capability.** Select one exact catalog model and fixed prompt. Assess the unadapted model on source development incidents; if necessary, create a source-trained Distil model. Only call it source-capable after meeting a preregistered source threshold. Freeze that system and publish its source test performance. Do not promise capability or degradation before measurement.

**Realistic shift.** For example, move from controller firmware A to B with renamed components, documented event-template changes, altered units and a different production recipe's operating range. Keep physical fault semantics stable. Supply the metadata a real operator has, including units and recipe when relevant. Avoid random label permutations, hidden necessary thresholds or deleting all diagnostic evidence just to force failure. Include a metadata-aware rules/normalization baseline to expose shifts solved entirely by parsing.

**Independent splits.** Split complete simulator incidents before windowing or paraphrasing. All windows, renderer variants, seeded descendants and counterfactual variants of an incident remain together. Reserve separate source train/dev/test and target adaptation/dev/test incident families. Hold out machine identities, seeds, time realizations and surface templates where possible; freeze manifests and hashes. Paired source/target renderings may quantify a change only within the held-out partition, never across adaptation and test.

**Recovery comparison.** Run the frozen source model on both untouched source and target tests. Train the same supported student on target adaptation examples, with source replay if desired, and repeat both tests using identical prompts, preprocessing, decoding and evidence validation. If Distil starts each run from a catalog base, train version A on source data and version B on source-plus-target data: describe this honestly as a retrained adapted version, not resumed training from A or the paper's adapter.

**Metrics and controls.** Report incident macro-F1, per-class recall, normal false-alarm rate, evidence precision/recall, invalid/missing evidence rate, JSON validity, and abstention coverage/accuracy. Aggregate correlated windows within incidents; bootstrap at incident level. Show source retention, target degradation and target recovery with test counts and intervals. Add unadapted base, prompted base with configuration examples, and deterministic normalization/rules baselines. Keep any detector identical across systems or ablate it. Record full-run completion, model revision, dataset hash, effective training settings, latency percentiles and peak memory.

**Copy:** synthetic instruction supervision, multi-event context, concise diagnosis with useful supporting explanation, parameter-efficient training, human spot-checks. **Replace:** underspecified checkpoint names, unconstrained teacher truth, global subjective scoring, asymmetric pre-detection, arbitrary seven-log cutoff and incomplete evaluation. This yields a plausible demo and an auditable experiment; success remains an empirical outcome.

## Preservation provenance

- Downloaded version: `https://arxiv.org/pdf/2605.06330v1`, 2026-11-29; 27 pages.
- PDF SHA256: `3892bac7f7f3d0fd9548a166a9a6401b8a2a974e46cf7f3166aa2af490ed59e8`.
- Extracted text SHA256: `d0398efd8324916dc4e564f6546fa42c9d64fa283e725f2a6196d3c9f85688be`.
- Extraction: bundled Python `pypdf.PdfReader`, one-based PDF page markers; 74,424 characters. Reading order and glyph spacing can differ from the original, so use the PDF for figures/tables.
- No training, model download, account mutation or git commit performed.
