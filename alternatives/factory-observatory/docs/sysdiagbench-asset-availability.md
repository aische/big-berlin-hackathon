# SysDiagBench: asset availability

Checked 2026-11-28. This supplements `factory-log-research-shortlist.md` with primary-source availability evidence.

**Decision:** the paper supports the idea of adapting a small model for industrial diagnostics, but does not provide a verified downloadable robotics specialist or training dataset. Amazon's public base checkpoint is a usable starting point for new training; it is not the paper's trained model.

| Asset | Verified status | Evidence |
| --- | --- | --- |
| SysDiagBench data | Authors explicitly withhold public release in both the 2024 and 2025 papers. No later public release found. | The original §3 says the underlying data cannot be published because of privacy concerns. The 2025 §8 says sensitive company product/customer information precludes public release. [2024 paper](https://arxiv.org/html/2410.09084v1#S3); [2025 paper, §§3 and 8](https://openreview.net/attachment?id=fBCi9XsFdS&name=pdf). |
| Exact robotics QLoRA adapter / merged checkpoint | **Not found**, rather than proven never released. No verified repository, model ID, adapter file, or download link identified. | The papers identify the base model and describe training/results, but provide no release location for the trained robotics weights. [2024 paper, §5 and Appendix C.4](https://arxiv.org/html/2410.09084v1); [2025 paper, §5](https://openreview.net/attachment?id=fBCi9XsFdS&name=pdf). |
| Paper-specific preprocessing, training, and evaluation code | **Not found.** Published methods/prompts are available, but no verified task-code repository was identified. | The code citation is to the general Axolotl training framework, not an author repository implementing SysDiagBench. [2024 methods and references](https://arxiv.org/html/2410.09084v1); [2025 methods and references](https://openreview.net/attachment?id=fBCi9XsFdS&name=pdf). |
| `amazon/MistralLite` base weights | Public Hugging Face model; model license is **Apache 2.0**. | Amazon's model card includes the model ID, loading instructions, license, and an AWS inference-code link. It describes a Mistral-7B-v0.1 derivative enhanced for context up to 32K tokens. [Official model card](https://huggingface.co/amazon/MistralLite). |

## Which model is the reported specialist?

The 2024 paper's Mistral-Lite-7B QLoRA variant achieves mean similarity score 3.27, compared with 2.39 for its base and 2.52 for GPT-4. This is judged root-cause-description similarity, not percent accuracy. Its stated default uses rank 32, NF4 plus double quantization, and three training epochs. Appendix C.4 explicitly links the starting model to `amazon/MistralLite`. Downloading that base alone does not reproduce the reported trained variant. [Paper, §5 and Appendix C.4](https://arxiv.org/html/2410.09084v1).

## Later-release check and limits

The current [arXiv record](https://arxiv.org/abs/2410.09084) lists only v1, submitted 6 October 2024. Later versions titled *Diagnosing Robotics Systems Issues with Large Language Models – A Case Study* appeared at the ICLR 2025 [Deep Learning for Code workshop](https://openreview.net/attachment?id=fBCi9XsFdS&name=pdf) and [Foundation Models in the Wild workshop](https://openreview.net/pdf/a169af0c3c85ea6b1222e0a606269a39f0df1112.pdf). These still describe an internal dataset and withhold release; the later papers do not resolve the asset gap.

Searches included the exact paper title and arXiv ID, `SysDiagBench` with code/weights/release terms, GitHub- and Hugging Face-restricted searches, and later-year searches. No verified later release surfaced. This is a bounded search result, not proof that an unindexed release cannot exist. Some direct OpenReview pages required browser verification; their PDF attachments were accessible. Hugging Face file-list/API requests were blocked or rate-limited, so individual weight files were not downloaded or integrity-checked. No authors were contacted.

The base model's Apache license does not establish an availability or license grant for the separate proprietary dataset or unpublished robotics adapter.
