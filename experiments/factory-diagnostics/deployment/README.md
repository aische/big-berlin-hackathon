# Local adapter deployment

The Distil artifact contains a PEFT LoRA adapter, not base weights. `distil_run.py poll` downloads it only after successful training and checks every archive member before extraction. `artifacts.json` records its location and tarball hash.

Convert with `python3 experiments/factory-diagnostics/deployment/convert_adapter.py`. This uses the official llama.cpp converter pinned to `cd959bae9`, matching installed llama-server 0.9.0 build 12110. Dependencies are isolated in `.venv`; downloaded third-party tooling, environments and weights are ignored by git. No full base-model merge is needed.

The downloaded base configuration is from [Qwen/Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507), SHA-256 `5beea1a4a34c62782bfb2f911c606741a3bab8f92d80a118fa053c28af12e8ba`. Conversion uses this local config and never downloads base weights. The output is an F16 LoRA GGUF with `conversion.json` recording all hashes.

The local runtime uses the separately downloaded Q8_0 base GGUF and this adapter. Its paired base/tuned comparison differs from the platform's training precision and development evaluation. Both local arms must use the exact `training/job_description.json` task_description as system prompt, the same inputs and decoding settings, and the same quantized base. Use no label grammar or answer repair that would conceal invalid outputs.

Platform metrics and exported predictions cover development only. Final source/retrofit evaluations are produced independently by the local evaluator. Evidence snippets shown in the application come from input/simulator records, not generated model rationale.
