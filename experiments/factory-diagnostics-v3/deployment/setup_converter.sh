#!/usr/bin/env bash
set -euo pipefail
deployment_dir="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$deployment_dir/.cache" "$deployment_dir/tooling"
export UV_CACHE_DIR="$deployment_dir/.cache/uv"
export UV_PYTHON_INSTALL_DIR="$deployment_dir/python"
curl --fail --location --silent --show-error \
  https://codeload.github.com/ggml-org/llama.cpp/tar.gz/cd959bae9 \
  -o "$deployment_dir/.cache/llama.cpp.tar.gz"
expected_archive_sha=c60a3c6dc22a80af2f491261dea6ef6f314292b81b3278eaefd5e0aadbed3d10
actual_archive_sha="$(shasum -a 256 "$deployment_dir/.cache/llama.cpp.tar.gz" | cut -d ' ' -f 1)"
if [ "$actual_archive_sha" != "$expected_archive_sha" ]; then
  echo 'Official converter archive hash changed; inspect before installing.' >&2
  exit 1
fi
tar -xzf "$deployment_dir/.cache/llama.cpp.tar.gz" -C "$deployment_dir/tooling" --strip-components=1
uv venv --python 3.12 "$deployment_dir/.venv"
uv pip install --python "$deployment_dir/.venv/bin/python" -r "$deployment_dir/requirements-lock.txt"
"$deployment_dir/.venv/bin/python" "$deployment_dir/tooling/convert_lora_to_gguf.py" --help
