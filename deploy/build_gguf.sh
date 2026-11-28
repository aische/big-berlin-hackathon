#!/bin/zsh
# Turn a downloaded distil labs SLM into a quantized GGUF for llama-server.
#   deploy/build_gguf.sh <slm dir with model-adapter/> <output name> [quant, default Q4_K_M]
# Writes deploy/models/<name>-<quant>.gguf; intermediate files go to deploy/work/ and are removed.
set -e
cd "$(dirname "$0")/.."
SLM=$1; NAME=$2; QUANT=${3:-Q4_K_M}
WORK=deploy/work/$NAME; mkdir -p $WORK deploy/models
.venv/bin/python deploy/merge_adapter.py $SLM/model-adapter $WORK/merged
.venv/bin/python .tools/llama.cpp/convert_hf_to_gguf.py $WORK/merged --outfile $WORK/$NAME-f16.gguf --outtype f16
llama-quantize $WORK/$NAME-f16.gguf deploy/models/$NAME-$QUANT.gguf $QUANT
rm -rf $WORK
ls -la deploy/models/$NAME-$QUANT.gguf
