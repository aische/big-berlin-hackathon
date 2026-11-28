# pilot: Qwen3.5-2B on smoke-1 (throwaway)

Dataset: S1 284d2053-98ea-4f54-b38a-5470df8bed03 (233 train rows = 8 seeds + 225 smoke rows; 150 test rows)
Purpose: early stock-vs-fine-tuned comparison and an early test of download -> GGUF -> llama-server -> dashboard.
Not part of the ledger's iterations (trained on a smoke side branch, not on the best Dataset).
Config: Dataset config unchanged (2 epochs, batch 4x4, lr 2e-4). Price (dry run): $0.32 (1,241,996 SFT tokens).
SLM: 6ef85e4c-e480-490a-957d-40e0ef6cbd23, submitted 2026-11-28.

## Result
- llm-as-a-judge: base 0.588 -> tuned 0.911 (reference-free 0.625 -> 0.919; binary 0 -> 0.28).
- Local strict scorer (eval/score.py, eval/preds/pilot_qwen3.5-2b_smoke233.jsonl): 'all' 0.893 (stock Qwen3.5-2B via Ollama 0.233), diagnosis 0.900, traps 13/15, valid JSON 150/150.
- Timing: ~33 min GPU queue/setup, 156 s training, ~10 min evaluation.
