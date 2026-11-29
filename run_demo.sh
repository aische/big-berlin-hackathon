#!/bin/bash
# One command for the live demo: fine-tuned 0.8B + fine-tuned 350M (+ the stock 0.8B if Ollama has it).
#   ./run_demo.sh                   # then open http://127.0.0.1:8000
#   ./run_demo.sh --port 8001       # extra arguments go to the dashboard (python3 -m app --help)
# Needs: python3 with pyyaml, llama.cpp (llama-server), optional Ollama with qwen3.5:0.8b for the stock model.
# Downloads the models on first run (~2.4 GB), starts llama-server for each, stops them again on Ctrl+C.
set -e
cd "$(dirname "$0")"
M=deploy/models
command -v llama-server >/dev/null || { echo "llama-server not found: brew install llama.cpp"; exit 1; }
python3 -c "import yaml" 2>/dev/null || { echo "pyyaml missing: pip3 install pyyaml"; exit 1; }
deploy/download_models.sh

healthy() { curl -s -m 2 "http://127.0.0.1:$1/health" | grep -q ok; }
started=""
serve() {  # base lora port alias
  if healthy "$3"; then echo "port $3: a llama-server is already running, using it"; return; fi
  llama-server -m "$M/$1" --lora "$M/$2" --jinja --host 127.0.0.1 --port "$3" --ctx-size 8192 --alias "$4" \
    --chat-template-kwargs '{"enable_thinking": false}' > "$M/$4.log" 2>&1 &
  started="$started $!"
}
trap '[ -n "$started" ] && kill $started 2>/dev/null' EXIT
serve qwen3.5-0.8b-base-F16.gguf fl200-0.8b-lora-F16.gguf 8080 fl200
serve lfm2.5-350m-base-F16.gguf fl200-350m-lora-F16.gguf 8082 fl200-350m
for port in 8080 8082; do
  for i in $(seq 1 60); do healthy $port && break; sleep 1; done
  healthy $port || { echo "llama-server on port $port did not start, see $M/*.log"; exit 1; }
done

models=(--model Fine-tuned-0.8B http://127.0.0.1:8080/v1 fl200 --model Fine-tuned-350M http://127.0.0.1:8082/v1 fl200-350m)
if curl -s -m 2 http://localhost:11434/api/tags | grep -q '"qwen3.5:0.8b"'; then
  models+=(--model Base http://localhost:11434/v1 qwen3.5:0.8b)
else
  echo "Ollama with qwen3.5:0.8b not found: showing the fine-tuned models only (ollama pull qwen3.5:0.8b to compare)"
fi
python3 -m app --same-windows "${models[@]}" "$@"
