# Industrial-Instruction: Distil feasibility

Checked 2026-11-28. User accepts evaluating a paper checkpoint separately and training the same supported base in Distil. This is source inspection; no training or inference has been run.

## Recommendation

This is a close fit for the proposed industrial benchmark mutation experiment. It supplies a generative 4B model, public industrial QA data, and evaluation code. The task is technical-document QA, including troubleshooting, rather than diagnosis from live robot logs. Use the released specialist as an optional external baseline and train the catalog base through Distil.

## Verified assets

- **Paper:** *Industrial-Instruction: An End-to-End Framework for Building Instruction-Tuning and Benchmark Datasets from Industrial Technical Reports* (August 2026 preprint). It constructs industrial QA from Panasonic technical documents and studies fine-tuning and retrieval. [Paper](https://arxiv.org/abs/2608.22817).
- **Exact base:** `Qwen3-4B-Instruct-2507`, explicitly named by both the author repository and Distil's supported-student catalog. This establishes a supported starting model, not guaranteed compatibility with the authors' custom checkpoint. [Author repository](https://github.com/parssky/industrial-instruction), [Distil catalog](https://www.distillabs.ai/docs/reference/supported-models/).
- **Weights:** `Parssky/industrial-instruction-qwen4b`, a full fine-tune rather than a QLoRA adapter. Its public file tree contains two safetensors shards, a weight index, configuration and tokenizer files, totaling about 8.06 GB. Files were inspected, not downloaded or executed. [Model card](https://huggingface.co/Parssky/industrial-instruction-qwen4b), [file tree](https://huggingface.co/Parssky/industrial-instruction-qwen4b/tree/main).
- **Data:** the current dataset card lists `pana_qa_v1` (Qwen-generated: 12,557 train / 1,000 test) and `pana_qa_claude_v1` (25,252 train / 1,000 test). Fields include question/options, reference answer IDs and documents. Prefer the open-teacher-generated subset for this project. Dataset metadata declares **CC-BY-NC-4.0** and notes source-document restrictions; the model card declares license **other**, not a verified permissive license. [Dataset](https://huggingface.co/datasets/Parssky/industrial-instruction-dataset), [model](https://huggingface.co/Parssky/industrial-instruction-qwen4b).
- **Published comparison:** on the Qwen-generated test split, with RAG, set-match accuracy improves from 28.50% to 42.00% and F1 from 46.57% to 63.48%. These are author-reported, not reproduced. The second model uses a different test split, so its higher headline score is not a controlled comparison against the first model. [Qwen model results](https://huggingface.co/Parssky/industrial-instruction-qwen4b), [second model comparison caveat](https://huggingface.co/Parssky/industrial-instruction-qwen4b-claude).

## Why it matches the mutation idea

The paper explicitly studies perturbed FailureSensorIQ questions and reports 0% on that metric for its base and tuned Qwen models. This is a reported failure on a separate benchmark, not a demonstrated failure on mutated Panasonic data. Reproduce the result and inspect answer parsing/label mapping before interpreting a zero as reasoning failure. The paper's discussion and conclusion disagree about whether every evaluated model scores zero; the detailed section reports 33% for RAG-Instruct-Llama3-8B. Do not repeat the broad conclusion. [Paper, section 5.2.3 and conclusion](https://arxiv.org/html/2608.22817v1).

## Proposed experiment, not an existing result

1. Start with the Qwen-generated data and its original evaluation format. Audit a small sample against supporting documents, particularly repeated questions and answers requiring information absent from the supplied excerpt.
2. Group related questions by source document/equipment family and semantic duplicate group before making train, development and sealed test splits. Keep every mutation of an original question in the same split.
3. Mutate wording into technician shorthand, abbreviations and incident tickets; reorder answer choices with correct answer remapping; add irrelevant context; vary equivalent units with consistent conversion. Preserve answerability. Treat changes to engineering conditions as new labeled examples, not label-preserving paraphrases.
4. Evaluate the supported base and optional paper checkpoint on clean and mutated tests. Keep evidence, prompt and decoding comparable. Include a prompt/retrieval baseline with the same context.
5. Train `Qwen3-4B-Instruct-2507` through Distil on original plus mutated training cases. LoRA is supported; `tuning.use_qlora: true` enables 4-bit NF4 base loading. This adapts the paper's full-fine-tuning experiment rather than reproducing its optimizer/method exactly. [Distil configuration](https://www.distillabs.ai/docs/reference/config/).
6. Report clean/shifted set-match accuracy and answer-set F1 for all models, plus measured latency. Score explanation quality separately if adding a generated explanation: the original answer labels do not validate arbitrary prose.

Demo concept: an offline factory maintenance assistant interprets differently phrased technician questions using the same equipment evidence. A UI shows the equipment, supplied evidence, baseline answer, adapted answer, and aggregate held-out scores. Prefer a small number of equipment families over an unbounded factory assistant. Model failure and improvement are hypotheses to test, not outcomes to script.

## Distil boundary

Distil validates exact catalog names. Its adapter-import command registers an SLM but explicitly does not train it; it is not evidence that arbitrary external checkpoints can be resumed. Start from the catalog base, as accepted by the user. The platform evaluates base and tuned students, but its prediction download contains only tuned predictions; collect external baseline predictions separately for a side-by-side demo. [CLI reference](https://www.distillabs.ai/docs/reference/cli/), [training documentation](https://www.distillabs.ai/docs/build/model-training/).

No platform job, model download, commercial-use determination or local-runtime validation was performed.
