"""Merge a distil labs LoRA adapter into its base model, for GGUF conversion.

  .venv/bin/python deploy/merge_adapter.py <model-adapter dir> <output dir>

Qwen3.5 is a vision-language model: the adapter's tensors live under model.language_model,
so the base is loaded as an image-text-to-text model (a causal-LM class finds no matching modules).
"""
import json
import shutil
import sys
from pathlib import Path

import torch
from peft import PeftModel
from transformers import AutoModelForImageTextToText, AutoProcessor

adapter, out = Path(sys.argv[1]), Path(sys.argv[2])
base = json.loads((adapter / "adapter_config.json").read_text())["base_model_name_or_path"]
print(f"base {base} + adapter {adapter} -> {out}", flush=True)

model = AutoModelForImageTextToText.from_pretrained(base, dtype=torch.bfloat16)
model = PeftModel.from_pretrained(model, str(adapter)).merge_and_unload()
model.save_pretrained(out, safe_serialization=True)
AutoProcessor.from_pretrained(base).save_pretrained(out)
# the tokenizer files and chat template the student was trained with win over the base's
for name in ("tokenizer.json", "tokenizer_config.json", "chat_template.jinja"):
    if (adapter / name).exists():
        shutil.copy(adapter / name, out / name)
print("merged", flush=True)
