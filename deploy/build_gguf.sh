#!/bin/zsh
# Turn a downloaded distil labs SLM into GGUF files for llama-server: the base model plus the LoRA adapter.
#   deploy/build_gguf.sh <slm dir with model-adapter/> <output name>
# Writes deploy/models/<base>-base-F16.gguf (once per base model) and deploy/models/<name>-lora-F16.gguf.
#
# Why base + adapter and not one merged model: merging the adapter into Qwen3.5 (a vision-language model)
# and saving it with transformers lost the fine-tune (the merged GGUF answered like the stock model, 0.17
# vs 0.96 on 30 test rows), while llama.cpp applying the adapter at runtime reproduces the platform's scores.
# Both files stay F16: the adapter's weight changes are small, quantizing would blur them.
set -e
cd "$(dirname "$0")/.."
SLM=$1; NAME=$2
ADAPTER=$SLM/model-adapter
BASE=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['base_model_name_or_path'])" $ADAPTER/adapter_config.json)
BASE_NAME=$(echo ${BASE#*/} | tr 'A-Z' 'a-z')
mkdir -p deploy/models
hf download $BASE >/dev/null
SNAP=$(ls -d ~/.cache/huggingface/hub/models--${BASE/\//--}/snapshots/*/ | head -1)
if [ ! -f deploy/models/$BASE_NAME-base-F16.gguf ]; then
  HF_HUB_OFFLINE=1 .venv/bin/python .tools/llama.cpp/convert_hf_to_gguf.py "$SNAP" \
    --outfile deploy/models/$BASE_NAME-base-F16.gguf --outtype f16
fi
HF_HUB_OFFLINE=1 .venv/bin/python .tools/llama.cpp/convert_lora_to_gguf.py --base "$SNAP" \
  --outfile deploy/models/$NAME-lora-F16.gguf --outtype f16 $ADAPTER
ls -la deploy/models/$BASE_NAME-base-F16.gguf deploy/models/$NAME-lora-F16.gguf
cat <<EOF

Serve it (thinking off, as the model was trained):
  llama-server -m deploy/models/$BASE_NAME-base-F16.gguf --lora deploy/models/$NAME-lora-F16.gguf \\
    --jinja --host 127.0.0.1 --port 8080 --ctx-size 8192 --alias fl200 \\
    --chat-template-kwargs '{"enable_thinking": false}'
EOF
