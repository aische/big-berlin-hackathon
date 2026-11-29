# Small Hugging Face checkpoints supported by Distil Labs

Verified 2026-11-28 against Distil's current public documentation and model-author Hugging Face pages. This is a checkpoint and license inventory, not a benchmark or hardware test. No weights were downloaded and no training was launched.

## Scope and identifier rules

Distil validates student names against its explicit catalog. The table below covers its 24 small checkpoints in the requested families; it omits larger models and Granite 4.2. Tool support is a platform property: all listed families support tools except Gemma 3 and SmolLM2. Distil recommends Qwen3.5-4B as the starting student. [Supported models](https://www.distillabs.ai/docs/reference/supported-models/)

Use the checkpoint name after `/` as `base.student_model_name`, preserving capitalization. Use the full `organization/checkpoint` identifier for the Hugging Face base weights. Distil publishes this mapping explicitly. [Local deployment](https://www.distillabs.ai/docs/deployment/local-deployment/)

## Verified checkpoints

Each checkpoint link is the model author's primary model card, including its declared license. Sizes in ordinary names are nominal; Gemma 4's effective-size exception is explained below. “No gate shown” means the public model page does not display a license-acceptance gate; it is not a guarantee about future repository access.

| Family | Exact Hugging Face checkpoint | Nominal size | Declared license | HF access |
| --- | --- | --- | --- | --- |
| Qwen3.5 | [Qwen/Qwen3.5-0.8B](https://huggingface.co/Qwen/Qwen3.5-0.8B) | 0.8B | Apache-2.0 | No gate shown |
| Qwen3.5 | [Qwen/Qwen3.5-2B](https://huggingface.co/Qwen/Qwen3.5-2B) | 2B | Apache-2.0 | No gate shown |
| Qwen3.5 | [Qwen/Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B) | 4B | Apache-2.0 | No gate shown |
| Qwen3.5 | [Qwen/Qwen3.5-9B](https://huggingface.co/Qwen/Qwen3.5-9B) | 9B | Apache-2.0 | No gate shown |
| Qwen3 | [Qwen/Qwen3-0.6B](https://huggingface.co/Qwen/Qwen3-0.6B) | 0.6B | Apache-2.0 | No gate shown |
| Qwen3 | [Qwen/Qwen3-1.7B](https://huggingface.co/Qwen/Qwen3-1.7B) | 1.7B | Apache-2.0 | No gate shown |
| Qwen3 | [Qwen/Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507) | 4B | Apache-2.0 | No gate shown |
| Qwen3 | [Qwen/Qwen3-8B](https://huggingface.co/Qwen/Qwen3-8B) | 8B | Apache-2.0 | No gate shown |
| Llama 3 | [meta-llama/Llama-3.2-1B-Instruct](https://huggingface.co/meta-llama/Llama-3.2-1B-Instruct) | 1B | Llama 3.2 Community | Gated |
| Llama 3 | [meta-llama/Llama-3.2-3B-Instruct](https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct) | 3B | Llama 3.2 Community | Gated |
| Llama 3 | [meta-llama/Llama-3.1-8B-Instruct](https://huggingface.co/meta-llama/Llama-3.1-8B-Instruct) | 8B | Llama 3.1 Community | Gated |
| LFM2 | [LiquidAI/LFM2-350M](https://huggingface.co/LiquidAI/LFM2-350M) | 350M | LFM 1.0 | No gate shown |
| LFM2 | [LiquidAI/LFM2-1.2B](https://huggingface.co/LiquidAI/LFM2-1.2B) | 1.2B | LFM 1.0 | No gate shown |
| LFM2 | [LiquidAI/LFM2-2.6B](https://huggingface.co/LiquidAI/LFM2-2.6B) | 2.6B | LFM 1.0 | No gate shown |
| LFM2.5 | [LiquidAI/LFM2.5-350M](https://huggingface.co/LiquidAI/LFM2.5-350M) | 350M | LFM 1.0 | No gate shown |
| LFM2.5 | [LiquidAI/LFM2.5-1.2B-Instruct](https://huggingface.co/LiquidAI/LFM2.5-1.2B-Instruct) | 1.2B | LFM 1.0 | No gate shown |
| Gemma 4 | [google/gemma-4-E2B-it](https://huggingface.co/google/gemma-4-E2B-it) | E2B* | Apache-2.0 | Ungated API metadata |
| Gemma 4 | [google/gemma-4-E4B-it](https://huggingface.co/google/gemma-4-E4B-it) | E4B* | Apache-2.0 | No gate shown |
| FunctionGemma | [google/functiongemma-270m-it](https://huggingface.co/google/functiongemma-270m-it) | 270M | Gemma | Gated |
| Gemma 3 | [google/gemma-3-270m-it](https://huggingface.co/google/gemma-3-270m-it) | 270M | Gemma | Gated |
| Gemma 3 | [google/gemma-3-1b-it](https://huggingface.co/google/gemma-3-1b-it) | 1B | Gemma | Gated |
| Gemma 3 | [google/gemma-3-4b-it](https://huggingface.co/google/gemma-3-4b-it) | 4B | Gemma | Gated |
| SmolLM2 | [HuggingFaceTB/SmolLM2-135M-Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct) | 135M | Apache-2.0 | No gate shown |
| SmolLM2 | [HuggingFaceTB/SmolLM2-1.7B-Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-1.7B-Instruct) | 1.7B | Apache-2.0 | No gate shown |

## Details that change the choice

- **Gemma 4 size:** E2B is 2.3B effective / 5.1B with embeddings; E4B is 4.5B effective / 8B with embeddings. The cards separately list about 150M vision-encoder and 300M audio-encoder parameters. Plan storage and memory from the actual checkpoint, not the E2B/E4B label. [Google model card](https://huggingface.co/google/gemma-4-E2B-it#models-overview)
- **Gemma access discrepancy:** Distil's deployment page broadly calls Gemma gated, but Gemma 4 cards declare Apache-2.0 and display no acceptance form. E2B's HF API explicitly reports `gated: false`; E4B's API was not accessible through the research tool, so its gate status is page-observed only. Gemma 3 and FunctionGemma visibly require accepting Google's terms. [E2B metadata](https://huggingface.co/api/models/google/gemma-4-E2B-it), [E4B card](https://huggingface.co/google/gemma-4-E4B-it), [Distil deployment](https://www.distillabs.ai/docs/deployment/local-deployment/)
- **LFM license:** LFM 1.0 is a custom license, not Apache-2.0. Its license defines a $10M annual-revenue threshold and imposes commercial-use conditions; review section 5 for the intended deployment. [LiquidAI license](https://huggingface.co/LiquidAI/LFM2.5-1.2B-Instruct/blob/main/LICENSE)
- **Tiny tool specialist:** FunctionGemma is specifically intended for fine-tuning a particular function-calling task, including multi-turn cases; its 270M size should not be read as a general assistant quality claim. [Google FunctionGemma card](https://huggingface.co/google/functiongemma-270m-it#description)
- **Open weights and license are different attributes:** The Llama, LFM, and older Gemma rows carry custom terms. Preserve those distinctions instead of describing all checkpoints as Apache-licensed or unrestricted.

## Fit to this project's docs

**Latest user scope:** two candidate products, real-time Wi-Fi/security log categorization and manufacturing issue classification. Public datasets only; the Wi-Fi input format is not selected. For these bounded classification tasks, prioritize `Qwen3-0.6B` / `Qwen3.5-0.8B` as small experiments and `Qwen3.5-2B` as a larger comparison. The broader triage/agent recommendations below remain alternatives. These are proposed experiments, not measured latency or accuracy rankings. Use separate domain training/evaluation sets, and measure arrival-to-decision latency including any event-window delay.

The project prioritizes an offline laptop demonstration, a measurable improvement over the base model, and public data. Earlier [verticals](verticals.md) prefer 1B–3B; the more detailed [hackathon instructions](full-instructions.md) allow 0.6B–4B and explicitly recommend several Qwen, Llama, and Liquid students. The [factory research](smart-factory-slm-research.md) distinguishes maintenance interpretation from actual failure prediction. The rankings below are recommendations to test, not measured model comparisons.

| Priority | Candidate | Proposed job |
| --- | --- | --- |
| First balanced run | `Qwen3.5-2B` | Maintenance evidence extraction, structured fault triage, or a bounded diagnostic tool plan; fits the earlier size preference |
| Larger comparison | `Qwen3.5-4B` | More complex evidence combinations and multi-step outputs, if laptop latency is acceptable |
| Small classifier | `Qwen3-0.6B` or `Qwen3.5-0.8B` | Alarm category, log routing, policy labels; do not assume sufficient capacity for general diagnosis |
| Text-only alternative | `Qwen3-1.7B` | A compact task-specific text model for extraction or classification |
| Edge architecture alternative | `LFM2.5-1.2B-Instruct` | Short structured outputs where measured device speed matters; custom license |
| Independent family baseline | `Llama-3.2-3B-Instruct` | A 3B alternative to compare against Qwen using identical data |
| Specialized alternative | `functiongemma-270m-it` | Mapping a short request into a small fixed catalog of tool calls |

For the public-data factory proposal, start with Qwen3.5-2B and Qwen3.5-4B on the same frozen data split. If the final task is only a label, start with the 0.6B/0.8B pair instead. Use the same retrieval context and scoring logic for base and tuned models. A model's general benchmarks do not establish it as the best industrial model.

### Platform constraints that affect the choice

- **Catalog support is exact-checkpoint support.** A supported Qwen backbone does not establish support for an arbitrary community fine-tune of it. `PEGAAICC/emsLLM-4B`, Chronos, MOMENT, TimesFM, LogBERT, Phi-4-mini, and MedGemma are absent from the checked student catalog. Their general fine-tunability does not qualify them for this Distil-only list. [Catalog validation](https://www.distillabs.ai/docs/reference/supported-models/)
- **Vision is possible on the platform:** Qwen3.5 can be used with image inputs, but visual tasks require supplied images, a vision-capable teacher/judge, and a question-answering workflow. Synthetic image generation is not provided. The local event brief specifies a text-only teacher, so this is an additional platform option, not a drop-in change to the weekend configuration. [Vision workflow](https://www.distillabs.ai/docs/reference/vision-models/), [event settings](full-instructions.md)
- **Thinking is a separate choice:** Qwen3-4B-Instruct-2507 does not support Distil's thinking switch; Qwen3.5-4B does. For short classification or JSON tasks, begin with thinking disabled and measure whether enabling it helps enough to justify the extra output. [Reasoning support](https://www.distillabs.ai/docs/reference/reasoning-models/)

### Reconcile conflicting deployment notes

The older `verticals.md` statements that tools require Llama and that Ollama is the default route should not guide this model choice: the current catalog supports tools across several families. Public deployment documentation specifies **vLLM**, explicitly excludes Ollama from supported serving, and exports a LoRA adapter that requires the separate HF base weights. [Current deployment contract](https://www.distillabs.ai/docs/deployment/local-deployment/)

The local `full-instructions.md` separately supplies an event-specific Apple Silicon path: merge the adapter, convert to GGUF, quantize, then serve with llama.cpp. Treat that as a distinct recipe and test it early on the selected model. A 4-bit weight-size estimate is not total RAM: context state, runtime buffers, and conversion steps also need memory. No local serving route was executed during this research.

## Verification limits

Catalog membership, identifiers, card licenses, and visible gates were checked. Training success, task accuracy, inference latency, quantization quality, local runtime compatibility, and device memory use were not tested. Recheck the exact Distil catalog and chosen checkpoint immediately before a training run.
