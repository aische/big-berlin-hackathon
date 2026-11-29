# size sweep: how small can the student be?

Dataset: D2 d3a0bab5-30fa-4fcb-a963-7a9e6e978dec (1,512 train rows, 150 test rows), same as M2r (Qwen3.5-0.8B, 0.965)
Change: none to the data; only base.student_model_name (one config per student in input/)
Settings: 2 epochs, batch 4x4, lr 2e-4
Price (dry run): $0.81 each, 8,085,798 SFT tokens (low tier); $3.24 total
Submitted: 2026-11-29 10:36 CET, balance before $196.85

| Student | Params | SLM | Status | Judge (base -> tuned) | Strict 'all' |
|---|---|---|---|---|---|
| Qwen3-0.6B | 0.6B | e6f57b25-0d5e-49a8-975c-8fa4cd83bd33 | done 11:04 (28 min) | 0.179 -> 0.935 | 0.927 (traps 15/15, normal 14/15, sensor 24/24; misses early warnings) |
| LFM2.5-350M | 350M | 1fe1f559-637d-45c5-a4d9-e03a0d05ca39 | done 11:03 (27 min) | 0.112 -> 0.913 | 0.900 (traps 15/15, normal 13/15, sensor 24/24; misses early warnings) |
| gemma-3-270m-it | 270M | 7bf8581a-9c0a-41e8-a700-37cdfee6c7d9 | JOB_FAILURE 11:08, refunded | - | - (platform: eval vLLM rejects LoRA on lm_head) |
| SmolLM2-135M-Instruct | 135M | b4b897e4-f443-400f-87e7-5bd2e2cceffe | done 10:54 (18 min) | 0.017 -> 0.392 | 0.187 (traps 0/15, normal 2/15; mixes up faults) |
