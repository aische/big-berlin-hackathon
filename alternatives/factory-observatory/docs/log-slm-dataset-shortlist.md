# Short-log and maintenance-text datasets for a Distil SLM pilot

Reviewed 2026-11-29. Research only: no installations, platform jobs, paid calls, model evaluations, or changes to existing experiments. Public metadata and small sample files were inspected in `/tmp/log-slm-research`. **Facts** below come from linked primary sources; **audit** denotes calculations on downloaded files; **proposal/inference** denotes our design judgment.

## Recommendation and decision

**GO: MaintIE, narrowly framed as an offline industrial maintenance condition coder.** A technician enters a short maintenance note; a supported Distil student emits the condition types actually described. This is industrial asset-maintenance text, including heavy mobile equipment, rail, mineral processing, and infrastructure—not a released factory PLC stream. Its expert annotations provide a defensible supervised target without inserting a domain manual into each input. [Original paper, §4](https://aclanthology.org/2024.lrec-main.954.pdf)

**NO-GO for claiming this is equipment root-cause prediction, severity prioritization, or demonstrated superiority of SLMs.** Those outcomes are not MaintIE's labels. The empirical hackathon question is whether Distil tuning improves a small model's held-out condition-coding quality. Small offline deployment is a design rationale; latency, memory, and comparative hardware benchmarking are outside the clarified scope and remain unmeasured.

**Proposed edge/factory demonstration:** a maintenance-station interface replays held-out industrial notes, receives a local condition code, and adds a structured entry to a simulated asset-maintenance board. The simulation is the presentation layer; its generated events are not passed off as real manufacturing evidence. The model receives only the note and a compact fixed task definition. The specialization claim concerns consistent coding of maintenance language on-device, with no long retrieved manual in each request.

If automatic event logs are essential, **BGL is the fastest fallback**, explicitly presented as an IT/supercomputer alert classifier. If injected root-cause labels are essential, **RCAEval is more appropriate but not an immediate short-input training set**: a label-blind evidence-selection audit comes first. **Hadoop is not recommended as the main training source** because independent runs are few and label corrections are unresolved in the downloaded archive.

| Rank | Candidate | Existing target | Domain truth | Decision for this hackathon |
|---|---|---|---|---|
| 1 | MaintIE gold | Expert entity/condition and relation annotations | Real industrial maintenance notes | GO for condition coding; no root-cause/severity claims |
| 2 | Loghub BGL | Per-message alert tag; binary alert/non-alert derivable | Real supercomputer logs | GO for a quick IT event-classification fallback; weak evidence that fine-tuning is needed |
| 3 | RCAEval RE2 / RE3 | Injected fault and root-cause service | Experimental microservice systems | Conditional; larger preparation burden, no verified short-window sufficiency |
| 4 | Loghub Hadoop | Normal or one of three injected failures, per application | Experimental IT cluster | NO-GO as primary source; useful small diagnostic demonstration after label audit |

This updates rather than repeats the earlier [manufacturing evidence](manufacturing-log-finetuning-evidence.md), [factory shortlist](factory-log-research-shortlist.md), and [simulation evidence](factory-simulation-evidence.md): the new work verifies actual file schemas, examples, usable label counts, and concrete blockers. It does not return to long-reference document QA.

## 1. MaintIE: strongest industrial short-text pilot

**Access and exact files.** The author repository and paper explicitly release the corpus under MIT; no login or approval gate was encountered. The [license file](https://raw.githubusercontent.com/nlp-tlp/maintie/main/LICENSE.md) contains MIT text with placeholder copyright fields; preserve the supplied file and cite the authors. Downloads: [gold_release.json](https://raw.githubusercontent.com/nlp-tlp/maintie/main/data/gold_release.json), [silver_release.json](https://raw.githubusercontent.com/nlp-tlp/maintie/main/data/silver_release.json), and [scheme.json](https://raw.githubusercontent.com/nlp-tlp/maintie/main/data/scheme.json). The authors describe 1,076 expert-annotated gold texts and 7,000 coarse silver texts. Silver has five top-level entity types, so it does **not** directly supply the fine condition labels proposed here. [Repository/data description](https://github.com/nlp-tlp/maintie/blob/main/README.md), [training variants](https://raw.githubusercontent.com/nlp-tlp/maintie/main/MODELS.md)

**Actual schema.** Each record has `text`, `tokens`, `entities:[{start,end,type}]`, and `relations:[{head,tail,type}]`. Entity offsets are token positions with exclusive ends; relation endpoints index the entity array. There are no released timestamps, work-order incident IDs, or company IDs in these rows. Thus an incident/time/company holdout cannot be honestly claimed. [Raw gold file](https://raw.githubusercontent.com/nlp-tlp/maintie/main/data/gold_release.json), [author conversion code](https://raw.githubusercontent.com/nlp-tlp/maintie/main/models/create_datasets.py)

**Audit of the 817,880-byte gold file.** There are 1,076 rows, 1,075 distinct exact text strings, and 2–12 source tokens per text, mean 5.69. The five selected annotation types occur in the following numbers of rows; counts overlap in eight rows:

| Proposed output value | Exact source annotation | Rows |
|---|---|---:|
| `failed` | `State/UndesirableState/FailedState` | 211 |
| `degraded` | `State/UndesirableState/DegradedState` | 44 |
| `undesirable_state` | `State/UndesirableState` | 133 |
| `undesirable_process` | `Process/UndesirableProcess` | 146 |
| `undesirable_property` | `Property/UndesirableProperty` | 32 |
| Empty condition set | None of those five annotations | 518 |

These are measured annotation counts, not independent incidents or a balanced fault taxonomy. One exact duplicate exists; near-duplicate frequency has not yet been exhaustively measured. [Audited source](https://raw.githubusercontent.com/nlp-tlp/maintie/main/data/gold_release.json)

**Real examples, with mechanically projected outputs.** These inputs and annotations are in the released gold file; the compact JSON is our proposed serialization, not a new diagnosis:

```text
Input:  <id> air conditioner thermostat not working
Output: {"conditions":["failed"]}

Input:  <id> air leak
Output: {"conditions":["undesirable_process"]}
```

The first record annotates token span `[4,6)` as `FailedState` and links it to the thermostat. The second annotates `[2,3)` as `UndesirableProcess`. Neither supplies a physical cause. [Original records](https://raw.githubusercontent.com/nlp-tlp/maintie/main/data/gold_release.json)

**Why short context works, and what it loses.** The released texts are already short, normalized, and sanitized; no truncation is required. The annotation scheme distinguishes adverse static states from adverse ongoing processes. This makes a bounded site vocabulary learnable in principle, but many examples may be solved by lexical cues. The release does not establish performance on raw misspellings, speech transcripts, longer reports, or previously unseen machinery. [Normalization description](https://github.com/nlp-tlp/maintie/blob/main/README.md), [state/process definitions](https://raw.githubusercontent.com/nlp-tlp/maintie/main/SCHEME.md)

**Proposed pilot.** Project gold annotations into the five-value set above. Use approximately 700–750 training notes, 100–150 development notes, and 150–200 test notes, adjusted after grouping and rare-label counts. No additional examples are created by slicing one note. Start with existing gold labels; do not replace them with teacher guesses. Optional later synthetic expansion should remain training-only, small, and validated. Asset/condition relation extraction is a possible next step if the simple label task is already solved, not a reason to inflate this pilot immediately.

**Leakage and split plan.** Deduplicate exact text first; cluster near-identical notes and repeated asset/symptom templates into indivisible groups before stratifying. Freeze the clusters without using model predictions. Report a second small challenge slice with unseen asset/symptom combinations; distinguish it from a strict unseen-vocabulary test. Do not imply that normalization erased all leakage. Public availability since 2024 creates possible pretraining exposure, but no evidence here proves that any selected base model saw it. Identical base/tuned tests measure incremental adaptation, not uncontaminated general intelligence.

**Minimal conventional comparison.** A condition-phrase dictionary and character/word TF-IDF linear classifier are strong inexpensive checks. They may be sufficient for these tiny normalized inputs. Keep this caveat brief in the demo; a full classifier study is not a prerequisite to the requested base-versus-tuned quality experiment.

## 2. BGL: ready event labels, explicitly IT

**Access.** [Full BGL.zip](https://zenodo.org/records/8196385/files/BGL.zip?download=1) is listed as 57.5 MB compressed; [BGL_2k.log](https://raw.githubusercontent.com/logpai/loghub/master/BGL/BGL_2k.log) is a directly accessible 317,150-byte sample. Full data contain 4,747,963 lines over 214.7 days according to the [Loghub catalog](https://github.com/logpai/loghub/blob/master/README.md). The [Zenodo record](https://zenodo.org/records/8196385) declares CC BY 4.0 in metadata but also states a research/academic-use notice requiring attribution and preservation of that notice. Record both rather than calling it an unrestricted commercial dataset. No access gate was encountered.

**Schema and labels.** A row contains alert tag, timestamp/date, machine/location identifiers, component fields, severity, and message. The first token `-` means non-alert; other tags mean alert. This is an alert annotation, not independently validated root cause, operational urgency, or future failure. Remove that first token from every model input. Severity is also an obvious shortcut and should be ablated if retained. [Owner's BGL description](https://raw.githubusercontent.com/logpai/loghub/master/BGL/README.md)

**Real sample pairs.** Keeping only the component, severity, and message from sample lines 1 and 104:

```text
Input:  KERNEL INFO instruction cache parity error corrected
Output: NON_ALERT

Input:  KERNEL FATAL data TLB error interrupt
Output: ALERT
```

The source tags are respectively `-` and `KERNDTLB`; outputs are deterministic mappings, not invented labels. [Source sample](https://raw.githubusercontent.com/logpai/loghub/master/BGL/BGL_2k.log)

**Audit of the 2,000-line sample.** 1,857 lines are non-alert and 143 alert, with 12 non-normal tag values and 1,367 distinct exact message bodies. All 143 alert lines carry `FATAL`, but another **204 `FATAL` lines are non-alert**. Thus “any FATAL means alert” is not correct even on this small sample. Exact message repetition and parameterized template repetition remain major split hazards. These are sample statistics, not the full dataset's class distribution or independent-incident counts.

**Proposed pilot.** For fastest preparation, use single-message input and binary label; a template-grouped split of the sample can test feasibility, though rare positive coverage may be insufficient. For a better test, select 1,500–3,000 records from the full file across separated chronological blocks, group repeated templates/bursts, and preserve natural prevalence in the test set. The public 2k sample is not a verified contiguous stream: do not concatenate adjacent sample lines into fictional event windows. A genuine 1–8-line window must come from contiguous full-file events, preferably grouped by node; label it from the retained lines only.

**Evidence and caveat.** A primary empirical analysis finds BGL labels largely identifiable from the event type itself; its simple unseen-event baseline is strong. Consequently, template lookup, log-level rules, or a TF-IDF linear classifier are meaningful sanity checks. Short inputs preserve the annotation signal, but this benchmark is weak proof of contextual reasoning or SLM necessity. Hold out time blocks and entire normalized message templates, remove absolute timestamps/IDs, and keep repeated bursts together. The number of independently verified incidents is not supplied by the row labels. [Critical dataset analysis, §III-B and §IV](https://arxiv.org/html/2309.02854v1)

## 3. RCAEval: real injected causes, conditional short-input suitability

**Access and labels.** The author's [HF dataset](https://huggingface.co/datasets/phamquiluan/RCAEval) declares MIT and exposes files without authentication. The original [Zenodo record](https://zenodo.org/records/14590730) declares CC BY 4.0; preserve provenance and attribution for the chosen distribution. [cases.parquet](https://huggingface.co/datasets/phamquiluan/RCAEval/resolve/main/cases.parquet) is a 31,157-byte index with case, system, injected fault, root-cause service, repetition, injection time, and telemetry sizes. RE1 is metrics-only; exclude it from a text-log pilot. RE2 has 270 cases, 90 per system, six fault types and three repeats per service/fault pair. RE3 has 90 code-fault cases, 30 per system. These are injected experiments in Online Boutique, Sock Shop, and Train Ticket—not manufacturing incidents. [Author benchmark description](https://github.com/phamquiluan/RCAEval)

**Exact example files.** For `re3ss_carts_f1_1`, the [file-tree API](https://huggingface.co/api/datasets/phamquiluan/RCAEval/tree/main/re3ss_carts_f1_1) lists [logs.parquet](https://huggingface.co/datasets/phamquiluan/RCAEval/resolve/main/re3ss_carts_f1_1/logs.parquet) (1,003,956 bytes), [inject_time.txt](https://huggingface.co/datasets/phamquiluan/RCAEval/resolve/main/re3ss_carts_f1_1/inject_time.txt), and a [root_cause.txt](https://huggingface.co/datasets/phamquiluan/RCAEval/resolve/main/re3ss_carts_f1_1/root_cause.txt) annotation. The index row reports **84,665 logs in a 24-minute case**, root service `carts`, fault `f1`, and no traces. Metadata and the 288-byte annotation were downloaded; this research did not download or parse its telemetry Parquet.

**Real annotation excerpt:** the published root-cause line contains `Request method 'POST' not supported` from service `carts`; the corresponding index target is `{"service":"carts","fault":"f1"}`. This is an **oracle-selected annotated line**, not proof that an unbiased short-window selector would find it. Do not place `root_cause.txt` in the input or use it to select test evidence. The stated log schema is `timestamp, container_name, message`; case labels live separately. [Dataset format](https://huggingface.co/datasets/phamquiluan/RCAEval/blob/main/README.md), [case-index rows](https://datasets-server.huggingface.co/rows?dataset=phamquiluan%2FRCAEval&config=cases&split=train&offset=675&length=30)

**What is unresolved.** A short logs-only excerpt may not distinguish CPU pressure, memory pressure, network delay/loss, and downstream symptoms. Some failures require metrics or traces. Ground truth is known, but sufficiency of the proposed input is unverified. Before considering training, manually inspect 12–20 whole incidents using a fixed label-blind selector: relative time, per-service first new templates, counts, and a strict token budget. If those inputs cannot support the labels, stop or explicitly switch to concise multimodal summaries. Do not solve this by copying the cause into an LLM-written summary.

**Leakage and size.** Raw directory names directly encode service and fault. Exclude paths, case IDs, root-cause files, and fault metadata from model-visible input; remap services consistently only if that matches the task. Split whole incidents and, for the harder test, keep all repetitions of each service/fault pair together. RE2's 90 cases per system represent only 30 repeated combinations, not thousands of independent windows. Cross-system transfer is a separate task with different candidate services. Public release does not establish absence of model-pretraining exposure. The author's blind task export addresses filename leakage. [Blind-view design](https://github.com/phamquiluan/RCAEval#evaluating-llm-agents)

**Decision:** better root-cause semantics than BGL, worse hackathon readiness. A 60–90-incident single-system pilot is possible only after the evidence audit; generating many excerpts does not increase independent sample size. Simple exception/service-frequency rules and metric-change ranking such as the released BARO implementation are relevant alternatives, without requiring a benchmark reproduction. No full RCAEval installation is needed merely to inspect selected files. [Owner's baseline examples](https://raw.githubusercontent.com/phamquiluan/RCAEval/main/README.md)

## 4. Hadoop: attractive four labels, insufficient clean independent runs

**Access and files.** [Hadoop.zip](https://zenodo.org/records/8196385/files/Hadoop.zip?download=1) is **3,416,419 bytes compressed**, verified by an HTTP byte-range response; Loghub's 48.61 MiB number is the raw-data size. The ZIP contains `abnormal_label.txt` and application/container logs. The GitHub directory provides only [Hadoop_2k.log](https://raw.githubusercontent.com/logpai/loghub/master/Hadoop/Hadoop_2k.log) and parsing samples; the often-assumed GitHub URL for `abnormal_label.txt` returns 404. License caveat is the same Loghub/Zenodo notice described above.

**Audit.** ZIP directory metadata contains **55 application directories**. Reading only its 444-byte compressed label member yields 11 normal applications, 28 machine-down, 7 network-disconnection, and 9 disk-full. Those are the **unrepaired downloaded labels**, not independently confirmed failures. Multiple containers and hundreds of thousands of messages do not create additional independent injected experiments. Raw lines have time, level, thread, logger/component, and message; the application-to-label mapping is external. [Archive](https://zenodo.org/records/8196385/files/Hadoop.zip?download=1), [generation description](https://github.com/logpai/loghub/blob/master/Hadoop/README.md)

The owner links a [label-error issue](https://github.com/logpai/loghub/issues/56) documenting six suspected wrong PageRank labels and warning WordCount was not exhaustively checked. The archive still contains original disputed assignments. Do not silently treat issue suggestions as authoritative replacement truth.

**Decision:** NO-GO for a primary fine-tuning dataset under a short deadline. A normal log excerpt can come from a failed application; applying the whole-job label to every short window creates weak or false supervision. Disk-full strings may trivially expose their label, while network disconnection versus a dead machine may be ambiguous locally. A later pilot must reconcile labels, group by application and experiment batch, withhold one workload when feasible, mask IDs/timestamps, and compare a few simple exception/count rules. A 35/10/10 application split would be an exploratory demonstration with large uncertainty, not a robust classifier evaluation. [Source task definition](https://github.com/logpai/loghub/blob/master/Hadoop/README.md)

## Bounded Distil task and finite quality evaluation

**Proposed MaintIE output contract:** `{"conditions":[...]}`, a unique sorted array drawn only from `failed`, `degraded`, `undesirable_state`, `undesirable_process`, `undesirable_property`. An empty array means **none of the selected conditions is annotated**, not “machine healthy.” Multiple values preserve multiple annotated conditions rather than inventing a priority rule. No severity, inferred cause, repair recommendation, or free-text explanation is required.

Use `question-answering`, not deprecated `classification`; each JSONL row contains a user input and assistant expected output. For example, reusing the real first MaintIE record above:

```jsonl
{"messages":[{"role":"user","content":"<id> air conditioner thermostat not working"},{"role":"assistant","content":"{\"conditions\":[\"failed\"]}"}]}
```

Set `synthgen.output_is_json: true` if generating JSON rows. A plain binary BGL task instead emits only `ALERT` or `NON_ALERT`. Exact-label scoring is supported; per-class/multilabel reports and invalid-output counts must be calculated from predictions. These constraints were verified against the installed [QA-format reference](/Users/rezabanazadeh/.agents/skills/distil-cli/references/data-preparation/question-answering.md).

For an explicitly small pilot, propose `Qwen3.5-0.8B` or `Qwen3-0.6B`; use `Qwen3.5-2B` if initial quality is poor and time/budget allow. `Qwen3.5-4B` is also supported and within the event limit. These are catalog-supported choices, not predictions of which will win. The default catalog recommends 4B; choosing smaller here tests the user's edge-specialization hypothesis. [Current supported models](https://www.distillabs.ai/docs/reference/supported-models/), [local hackathon instructions](/Users/rezabanazadeh/Projects/hackathons/deepmind-hackathon/hackathon/.claude/skills/distil-hackathon/SKILL.md)

**Minimum experiment:** freeze preprocessing, the grouped test, and output definitions; evaluate the same base SLM with a fixed few-shot prompt; tune through Distil; evaluate the tuned SLM on the identical test. Keep demonstrations separate from held-out scoring. An existing larger local model on the same short inputs is an optional context check, and a quick dictionary/linear baseline is useful if readily available. Neither requires building a new evaluation suite or delays the core experiment.

Report exact-set match, macro-F1 over the five condition labels, per-label support/precision/recall, false asserted conditions, missed conditions, and invalid JSON/out-of-vocabulary output counts. For BGL use binary macro-F1 plus false-alert and miss rates; do not report accuracy alone on a predominantly non-alert sample. Show raw counts so rare-label uncertainty is visible. A group bootstrap or paired error comparison can accompany the gain; do not overstate a few changed answers as conclusive improvement. A second tuning seed is optional if time permits. **No latency or memory measurements are required in this pilot, and no measured resource advantage should be claimed.**

**Label-preserving robustness proposals:** vary whitespace/casing, rename masked IDs consistently, and shift absolute timestamps while preserving intervals. Keep each original and all its variants in one split. For MaintIE, carefully reviewed abbreviation/typo variants may probe normalization robustness; they are synthetic challenges, not additional independent real test cases. For logs, retain counts and ordering where relevant. Do not mutate negation, severity, error codes, timeout values, event order, or failure-bearing words and assume the label stays valid. Template/lexical holdouts reduce memorization opportunities but cannot certify pretraining decontamination.

## Hackathon preparation budget and stop rules

**Estimated local preparation, not platform runtime:** 5–10 minutes to parse the small MaintIE gold file, validate spans, and project labels; 10–15 minutes to deduplicate/group, inspect 15–20 examples, and freeze a test; another 5–10 minutes to export Distil-format rows and a small evaluation script. These are planning estimates once access is ready. Model download, Distil provisioning, training, and teacher generation can take longer; previous slow provisioning is not overridden by a nominal training-time promise. No funds were spent in this research.

Proceed only if the agreed task is condition coding and the grouped test retains meaningful label coverage. If the base SLM already handles the task well, report that outcome; do not manufacture harder labels to force a tuning win. If tuned quality improves on the frozen test, the supported claim is **specialization improved this short industrial-maintenance task**. If it does not, the dataset remains usable but the specialization hypothesis is not demonstrated. If the intended product must diagnose physical causes from live factory logs, this shortlist provides no immediately verified turnkey dataset for that stronger claim.

## Deliberate exclusions and reproducibility notes

- **SysDiagBench:** motivating methodology, not a downloadable training source; the prior [asset audit](sysdiagbench-asset-availability.md) found private robot support data and no verified released task checkpoint. This pilot uses a supported Distil base and does not reproduce that checkpoint.
- **FALL/PIMS/SCADA-X:** the owner explicitly releases representative anonymized samples rather than a verified complete training corpus. Existing evaluation counts should not be mistaken for accessible rows. [Owner's release statement](https://github.com/log-detection/industrial_logs)
- **HDFS:** accessible binary block-session labels, but highly repetitive public patterns and no cause taxonomy make it less attractive than BGL for this particular short-input pivot. The dataset audit reports only 26,814 distinct sequences among 575,061 in its original-data analysis; do not transfer those counts to every HDFS derivative. [Primary analysis](https://arxiv.org/html/2309.02854v1)
- **Numeric industrial sensor sets:** FactoryNet, bearing data, and similar telemetry sets do not become natural language tasks by serializing numbers. Consider them only if text evidence adds a meaningful task; otherwise conventional time-series models are the natural comparison. No such fusion was verified here.

Fetched-file SHA-256 values for reproducing this inspection:

| File | SHA-256 |
|---|---|
| MaintIE `gold_release.json` | `ef811cf4ffd0c90e6a13b1369e24e9d1d08f9a294d873ab4fb1a580096d7d6e0` |
| Loghub `BGL_2k.log` | `2a819ea540909db682005c9cf948387a40729b5c2e9f19d430e29ce704825496` |
| RCAEval `cases.parquet` | `ec0008c90d0c97076bc98370ac824c3c5a49be95d00bd6d6044ea8061861d271` |

The report records a source snapshot, not permanent URL stability. Full BGL/Hadoop telemetry and RCAEval telemetry were not downloaded; Hadoop counts came from range-read ZIP metadata and its small label member. No student has been trained or scored on this proposal.
