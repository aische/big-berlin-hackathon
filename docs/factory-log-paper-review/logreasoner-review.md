# LogReasoner: methodology and artifact audit for the factory-log demo

Reviewed 2026-11-29. **Verdict: useful methodological inspiration; unsuitable as a ready-made, verified factory checkpoint or a reproducible benchmark for incident-level configuration-shift recovery.** Use a supported generative base model, original simulator incidents, grounded explanations, and a new independent evaluation. Describe the result as LogReasoner-inspired supervised adaptation, not a reproduction of its complete method.

## Scope and provenance

Read the complete [v1 paper](https://arxiv.org/html/2509.20798v1), including methods, experiments, ablations, limitations, references, and Appendix A; inspected the PDF appendix prompts. Compared the full HTML text with [v2](https://arxiv.org/html/2509.20798v2). The differences are title wording, two section headings, and an author's affiliation/email; no changed methodology or results appeared in that comparison. The latest [arXiv history](https://arxiv.org/abs/2509.20798) lists v2, September 27, 2025.

The original v1 PDF and a complete HTML-to-text extraction are adjacent as `logreasoner.pdf` and `logreasoner.txt`; SHA256 hashes and URLs are recorded in `logreasoner-provenance.json`. HTML extraction duplicates some math and does not transcribe figure-only text. The PDF retains it. Repository audit is pinned to [commit 5bc2ea60647b52c1fb35fbee552ac669402a3f89](https://github.com/LeaperOvO/LogReasoner/tree/5bc2ea60647b52c1fb35fbee552ac669402a3f89). Downloaded all released research JSON files, construction scripts, inference script, and relevant custom configs; no training or model inference was run.

## Compact paper evidence

**Reported, not reproduced:** workflow-template SFT → correct-solution SFT → DPO using teacher-corrected mistakes. Templates combine vendor troubleshooting knowledge and task examples; GPT-4o-2024-08-06 supplies supervision; bge-large-en-v1.5/DPP selects diversity. Training uses Qwen2.5-Instruct-1.5B/7B and Llama3.1-Instruct-8B. Two A100s; SFT: batch16, context2096, LR3e-5, five epochs; DPO: batch4, LR5e-6, five epochs, β0.1. Evaluation: temperature0, common three-shot prompts. [§§3–4.2](https://arxiv.org/html/2509.20798v1#S3)

Training AD uses LogPrompt templates; AD evaluation claims 20-message windows, 50,000 sessions per dataset. Training/evaluation separation is asserted. Security-device transfer tests generalization. [§§4.1–4.5.2](https://arxiv.org/html/2509.20798v1#S4)

Llama results: AD F1 BGL51.91→76.70, Spirit80.24→93.31; RCA accuracy switch17.63→54.63, router20.44→46.92. Security OOD: PFP F1 73.04, RCA accuracy35.4. These are percentage-point comparisons, not relative improvements. [Tables3–5/RQ2](https://arxiv.org/html/2509.20798v1#S4.SS5)

Reported construction cost: $0.015/thought, $0.018/preference, under$100 total; training time, training dollars, and local latency are unspecified. [§6.1](https://arxiv.org/html/2509.20798v1#S6.SS1)

## Exact models and released checkpoints

The publisher model IDs corresponding to the paper's model names are:

| Model | Publisher identity and license | Current Distil fit |
|---|---|---|
| Llama 3.1 8B Instruct | [`meta-llama/Llama-3.1-8B-Instruct`](https://huggingface.co/meta-llama/Llama-3.1-8B-Instruct), Llama 3.1 Community License | Catalog value `Llama-3.1-8B-Instruct` |
| Qwen2.5 1.5B Instruct | [`Qwen/Qwen2.5-1.5B-Instruct`](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct), Apache-2.0 | Not in inspected catalog |
| Qwen2.5 7B Instruct | [`Qwen/Qwen2.5-7B-Instruct`](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct), Apache-2.0 | Not in inspected catalog |

These are **foundation checkpoints**, not LogReasoner-trained weights. The audited tree contains no `.safetensors`, `.bin`, `.pt`, or `.pth` weights; GitHub releases and tags were empty; Hugging Face's model search for `LogReasoner` returned an empty list. No author-linked trained checkpoint was found. This establishes a release gap in inspected channels, not proof that no privately shared checkpoint exists. [Repository](https://github.com/LeaperOvO/LogReasoner), [releases API](https://api.github.com/repos/LeaperOvO/LogReasoner/releases), [HF model search API](https://huggingface.co/api/models?search=LogReasoner)

The README declares MIT, but the root has no standalone license file. The bundled LLaMA-Factory subtree has its own license. Vendor documents, upstream logs, model licenses, and the paper's arXiv license are separate; the README declaration does not establish redistribution rights for every upstream artifact. [README](https://github.com/LeaperOvO/LogReasoner/blob/5bc2ea60647b52c1fb35fbee552ac669402a3f89/readme.md), [bundled license](https://github.com/LeaperOvO/LogReasoner/blob/5bc2ea60647b52c1fb35fbee552ac669402a3f89/LLaMA-Factory-main/LICENSE)

## What the implementation actually establishes about LoRA

SFT and DPO describe objectives; LoRA describes which parameters are trained. They are compatible, not competing alternatives.

The **custom** [SFT config](https://github.com/LeaperOvO/LogReasoner/blob/5bc2ea60647b52c1fb35fbee552ac669402a3f89/LLaMA-Factory-main/examples/llama3_lora_sft_ldsm_2.yaml) explicitly sets `finetuning_type: lora`, all target modules, LR3e-5, five epochs, context2048, per-device batch12, gradient accumulation8, and `val_size: 0.005`. It references `reason_guidelines`, mapped to `all_thought_instruction_400.json`, and outputs `llama-thought400`. The referenced processed file is absent from the release.

The **custom** [DPO config](https://github.com/LeaperOvO/LogReasoner/blob/5bc2ea60647b52c1fb35fbee552ac669402a3f89/LLaMA-Factory-main/examples/llama3_lora_dpo.yaml) uses LoRA rank8, all targets, sigmoid preference loss, β0.1, LR5e-6, five epochs, context2048, per-device batch4, accumulation8, and only RCA/PFP preference datasets. Its output is `llama-onlydpo`; the local base path does not identify a 3.1 revision or intermediate checkpoint. There is no adapter continuation field documenting the complete final stage chain. [Dataset registry](https://github.com/LeaperOvO/LogReasoner/blob/5bc2ea60647b52c1fb35fbee552ac669402a3f89/LLaMA-Factory-main/data/dataset_info.json)

The [inference script](https://github.com/LeaperOvO/LogReasoner/blob/5bc2ea60647b52c1fb35fbee552ac669402a3f89/inference_with_vllm.py) enables vLLM LoRA, uses local base/adapter paths, and runs only a random 500-row RCA subset. It saves generated responses but does not calculate the imported metrics. The bundled generic `train_lora` examples use Meta-Llama-3-8B-Instruct with demo datasets; those are not the experiment configs.

**Inference:** LoRA is a substantiated implementation route. Exact rank, effective global batch, checkpoint lineage, selected training records, and final experiment recipe are not fully established. Do not claim the release reproduces every reported table by running its README command.

## Dataset identity: the sequence/template discrepancy

The observed training inputs are log templates or individual messages, generally with named placeholders. For example, RCA uses a single PIM registration alert and asks for one alert category; it does not provide a multi-event incident history. The RCA inference vocabulary has **six** categories: Event Trap, communicationsAlarm, qualityOfServiceAlarm, processingErrorAlarm, equipmentAlarm, environmentalAlarm. Released labels use `EventTrap` without the space. Counted evaluation files contain six distinct labels. [RCA data](https://github.com/LeaperOvO/LogReasoner/blob/5bc2ea60647b52c1fb35fbee552ac669402a3f89/data/evaluation/cause/alarm_hwrouters.json), [inference prompt](https://github.com/LeaperOvO/LogReasoner/blob/5bc2ea60647b52c1fb35fbee552ac669402a3f89/inference_with_vllm.py)

This is an alert taxonomy task. It should not be equated with locating the causal machine, component, or configuration change across temporal factory telemetry. Similarly, PFP is severity-derived message classification rather than time-to-failure forecasting. That interpretation is supported by the released [PFP prompt/construction script](https://github.com/LeaperOvO/LogReasoner/blob/5bc2ea60647b52c1fb35fbee552ac669402a3f89/code_for_data_construction/build_solution_instruction.py) and [evaluation rows](https://github.com/LeaperOvO/LogReasoner/blob/5bc2ea60647b52c1fb35fbee552ac669402a3f89/data/evaluation/pfp/error_test_hwrouters.json).

My direct file counts:

| Released artifact | Rows |
|---|---:|
| AD `all_solutions` | 3,063 |
| RCA / PFP / LSM `all_solutions` | 2,000 each |
| AD / RCA / PFP / LSM DPO | 735 / 1,396 / 566 / 174 |
| High-level guideline files | Four files, 500 each |
| RCA routers / switches / security / WLAN evaluation | 1,252 / 1,673 / 603 / 2,292 |

Sources: [enhancement files](https://github.com/LeaperOvO/LogReasoner/tree/5bc2ea60647b52c1fb35fbee552ac669402a3f89/data/enhance_data), [evaluation files](https://github.com/LeaperOvO/LogReasoner/tree/5bc2ea60647b52c1fb35fbee552ac669402a3f89/data/evaluation).

There is no AD evaluation file, window builder, sampled-session manifest, or incident-ID split in the research release. The release contains no representation of 50,000 20-message test sessions. **Resolution:** template-based AD training and sequence-based AD testing are distinct claims, so they need not logically conflict. However, the release verifies only the former and does not let us reconstruct or validate the latter. The record counts and selected task mixtures also differ from the paper recipe; the final selection stage is missing.

## Independent overlap audit and generalization limits

I extracted `Input Log:` suffixes from released DPO prompts, stripped surrounding whitespace, then matched exact input strings against each evaluation row. This avoids fuzzy matching assumptions. Counts below are evaluation **rows** whose input appears in DPO; duplicates in evaluation remain rows.

| Task and evaluation file | Exact DPO overlap / evaluation rows |
|---|---:|
| RCA Huawei routers | 372 / 1,252 |
| RCA Huawei switches | 361 / 1,673 |
| RCA Huawei security | 50 / 603 |
| RCA Huawei WLAN | 1,776 / 2,292 |
| PFP Huawei routers | 172 / 2,338 |
| PFP Huawei switches | 51 / 2,653 |
| PFP Huawei security | 7 / 2,027 |
| PFP H3C routers | 237 / 2,220 |
| PFP H3C switches | 221 / 1,508 |
| PFP H3C security | 36 / 1,473 |

Sources: [released DPO](https://github.com/LeaperOvO/LogReasoner/tree/5bc2ea60647b52c1fb35fbee552ac669402a3f89/data/enhance_data/dpo_data), [released evaluation](https://github.com/LeaperOvO/LogReasoner/tree/5bc2ea60647b52c1fb35fbee552ac669402a3f89/data/evaluation). RCA DPO has 1,396 rows but only 1,014 distinct extracted inputs; PFP has 566 rows and 555 distinct inputs. Comparing raw solution-generation inputs instead gives even larger intersections, including RCA routers565, switches612, security58.

These measurements establish **overlap in released artifacts**, not that the authors necessarily evaluated on those overlapping rows. They may have applied an unpublished exclusion/filter. The inference script does not implement that exclusion. Therefore the available artifacts cannot independently substantiate leakage-free results or completely novel security inputs. A security device label alone does not guarantee novel log templates.

Another visible shortcut: released PFP input strings contain `/[0-7]/` severity fields in every H3C row, every inspected Huawei router/switch/security row, and 2,244/2,252 Huawei WLAN rows. The release is therefore raw with respect to severity masking. A training or evaluation pipeline must explicitly remove them before using severity-derived labels. No PFP inference/masking path is supplied in the generic RCA evaluation script. This is a reproducibility gap, not evidence that the authors failed to mask during their private experiments.

The [SFT builder](https://github.com/LeaperOvO/LogReasoner/blob/5bc2ea60647b52c1fb35fbee552ac669402a3f89/code_for_data_construction/build_solution_instruction.py) checks whether the label occurs anywhere after the first word `answer`; it does not strictly parse the answer tag or validate rationale correctness. The [correction script](https://github.com/LeaperOvO/LogReasoner/blob/5bc2ea60647b52c1fb35fbee552ac669402a3f89/code_for_data_construction/correction_with_gpt.py) supplies ground truth and requests a natural-looking self-correction. Its `main` calls an undefined `get_data_from_chatGPT`, whereas the defined helper is `get_data_from_GPT`; the visible loop processes ten rows and saving is commented out. Treat these as research fragments to adapt, not an executable end-to-end product.

## Distil compatibility and the correct adaptation boundary

The current [supported model catalog](https://www.distillabs.ai/docs/reference/supported-models/) explicitly limits student names to listed values. Llama3.1-8B is the direct architectural match. For smaller local deployment, catalog values `Qwen3-4B-Instruct-2507` and `gemma-3-4b-it` are valid alternatives; generic `Qwen3-4B` is not the exact current ID. Their performance on our task is unmeasured, and neither is a LogReasoner checkpoint.

Distil's [config reference](https://www.distillabs.ai/docs/reference/config/) documents LoRA training, optional QLoRA, and an optional RLVR stage. It does not document a chosen/rejected DPO objective or arbitrary custom base/adapter import as student configuration. Its [training workflow](https://www.distillabs.ai/docs/build/model-training/) trains a catalog base on an uploaded/generated dataset; [local deployment](https://www.distillabs.ai/docs/deployment/local-deployment/) provides a deployment route. Consequently, the portable part is **data construction and supervised targets**, not the whole three-stage checkpoint lineage. Do not silently replace DPO with SFT and claim equivalence. Do not assume a second Distil job continues an earlier adapter unless supported explicitly.

Recommended application, as my design proposal:

1. Define the simulator's causal rules and a short diagnostic checklist. Generate source-domain incidents with a fixed fault vocabulary, including healthy incidents and ambiguous cases. Use deterministic simulator ground truth, rather than teacher guesses, for fault labels.
2. Train a source-capable student through Distil using source training incidents. Targets should be concise JSON: `fault_class`, `evidence_event_ids`, and a brief explanation tied to observed measurements. The teacher can help explain or vary phrasing, but verify its claims against simulator state and event IDs.
3. Freeze source and target holdouts before tuning. Split by incident/run seed, machine instance, and relevant configuration families before creating windows. Keep all windows, paraphrases, and counterfactual siblings of an incident together. Keep prompt examples out of holdouts.
4. Change a documented causal configuration: firmware message semantics, sensor units/calibration, alarm threshold/hysteresis, routing/topology, or retry policy. Include the operational context necessary to interpret changed meaning. Preserve the fault definition. Do not manufacture degradation by relabeling identical evidence without a contextual distinction.
5. Measure the frozen source model on source and shifted holdouts. If it remains strong on the shift, report robustness; do not cherry-pick final-test incidents to force a failure curve. Use separate development incidents to design the shift.
6. Collect labeled shifted **adaptation** incidents and hard cases. Generate corrected short, grounded targets. Train a second supported Distil model from the same base using source replay plus shifted training data. This creates a clean adaptation comparison even without adapter continuation. Call it retraining/adaptation, not continued fine-tuning of the source checkpoint.
7. Evaluate both models on the exact same untouched source and target incident sets. Report macro-F1, per-fault recall, false alarms on healthy incidents, exact class accuracy, event-evidence precision/recall, unsupported-claim rate, invalid JSON, and local latency. Bootstrap confidence intervals by incident. Report any source regression alongside target recovery.

The key difference from copying the release is that every scored output has independently checkable evidence, every evaluation example belongs to a disjoint incident, and the shift is tied to an operational change. Short explanations are a testable product contract; verbose self-correction prose alone is not proof of correct causal reasoning.

## Fit and feasibility decision

**Adapt:** a reusable diagnostic workflow; teacher-assisted construction of grounded answers; diverse coverage; deliberate collection of training mistakes; generative class-plus-evidence output; a small locally deployed model.

**Avoid:** treating a public base model as already factory-capable; importing author weights that are not released; assuming Qwen2.5 exists in Distil's catalog; reproducing DPO through an undocumented API; random row splits; unmasked severity shortcuts; six-class alert-taxonomy scores as evidence of factory root-cause localization; same-incident windows in both train and test; and claims of adaptation recovery without a source-capability measurement.

**Budget inference:** the original construction-cost statement is not a Distil quote and excludes local integration and human verification. Current Distil documentation says training is billed on training tokens × epochs at the student tier and supports a `--dry-run` quote. Use that and a timed smoke run; no defensible elapsed-time forecast follows from the paper. [Training/billing guidance](https://www.distillabs.ai/docs/build/model-training/)

**Go** for an original synthetic factory experiment inspired by this methodology. **No-go** for presenting the current repository as a downloadable factory specialist or using its results as a guarantee of held-out configuration-shift recovery.
