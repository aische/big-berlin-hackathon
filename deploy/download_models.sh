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

mkdir -p "$DIR"
for f in $FILES; do
  if [ -f "$DIR/$f" ]; then echo "already there: $f"; continue; fi
  echo "downloading $f"
  if curl -fL --progress-bar -o "$DIR/$f.part" "https://github.com/$REPO/releases/download/$TAG/$f"; then
    mv "$DIR/$f.part" "$DIR/$f"
  elif command -v gh >/dev/null; then  # e.g. while the repo is private: use the GitHub CLI login
    rm -f "$DIR/$f.part"
    gh release download "$TAG" -R "$REPO" -p "$f" -D "$DIR"
  else
    rm -f "$DIR/$f.part"; echo "download failed: $f"; exit 1
  fi
done
echo "models in $DIR:"; ls -lh "$DIR"/*.gguf
