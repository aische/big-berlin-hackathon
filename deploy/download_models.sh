#!/bin/bash
# Download the fine-tuned models and their base models (GGUF, for llama-server) from the GitHub release.
#   deploy/download_models.sh            # both models: 0.8B (~1.6 GB) and 350M (~0.76 GB)
#   deploy/download_models.sh --small    # only the 350M model
# Files land in deploy/models/ (or $MODELS_DIR). Existing files are kept.
set -e
cd "$(dirname "$0")/.."
REPO=aische/big-berlin-hackathon
TAG=v1.0
DIR=${MODELS_DIR:-deploy/models}
FILES="lfm2.5-350m-base-F16.gguf fl200-350m-lora-F16.gguf"
[ "$1" = "--small" ] || FILES="qwen3.5-0.8b-base-F16.gguf fl200-0.8b-lora-F16.gguf $FILES"

# fallback sources for the base models (public GGUFs on Hugging Face) if the release does not have them
fallback() {
  case "$1" in
    lfm2.5-350m-base-F16.gguf) echo https://huggingface.co/LiquidAI/LFM2.5-350M-GGUF/resolve/main/LFM2.5-350M-F16.gguf ;;
    qwen3.5-0.8b-base-F16.gguf) echo https://huggingface.co/unsloth/Qwen3.5-0.8B-GGUF/resolve/main/Qwen3.5-0.8B-BF16.gguf ;;
  esac
}

mkdir -p "$DIR"
for f in $FILES; do
  if [ -f "$DIR/$f" ]; then echo "already there: $f"; continue; fi
  echo "downloading $f"
  if curl -fL --progress-bar -o "$DIR/$f.part" "https://github.com/$REPO/releases/download/$TAG/$f"; then
    mv "$DIR/$f.part" "$DIR/$f"
  elif command -v gh >/dev/null && gh release download "$TAG" -R "$REPO" -p "$f" -D "$DIR" 2>/dev/null; then
    rm -f "$DIR/$f.part"  # e.g. while the repo is private: the GitHub CLI login works
  elif [ -n "$(fallback "$f")" ]; then
    echo "  not in the release, using the public base model from Hugging Face"
    curl -fL --progress-bar -o "$DIR/$f.part" "$(fallback "$f")" && mv "$DIR/$f.part" "$DIR/$f"
  else
    rm -f "$DIR/$f.part"; echo "download failed: $f"; exit 1
  fi
done
echo "models in $DIR:"; ls -lh "$DIR"/*.gguf
