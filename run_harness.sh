#!/bin/bash
# Run the Waldo Spells test harness.
# Usage: ./run_harness.sh [--full] [--tiers fast,better,smart] [--corpus path] [extra args]
#   --full  run all four tiers (fast,better,smart,edge) using sources.yaml (default is fast,better,smart)
#   Harper peer (research): ./run_harness.sh --tiers fast,harper,edge
#     Requires tools/harper/harper-cli (see research/harper-harness.md)

REPO_DIR="$(cd "$(dirname "$0")" && pwd)"
# Override any of these in the environment; defaults assume the Waldo checkout layout (repo beside WaldoAI).
export CT2_MODEL_PATH="${CT2_MODEL_PATH:-$REPO_DIR/models/gec-t5_small-ct2}"
export CT2_TOKENIZER_ID="${CT2_TOKENIZER_ID:-t5-base}"
export LLAMA_MODEL_PATH="${LLAMA_MODEL_PATH:-$REPO_DIR/../WaldoAI/models/smollm2local/model.gguf}"
export LLAMA_SERVER_BIN="${LLAMA_SERVER_BIN:-$REPO_DIR/../WaldoAI/models/llama-cpp/llama-server}"

[ -d "$CT2_MODEL_PATH" ]    || { echo "Missing CT2 model dir: $CT2_MODEL_PATH" >&2; exit 2; }
[ -f "$LLAMA_MODEL_PATH" ]  || { echo "Missing llama model: $LLAMA_MODEL_PATH" >&2; exit 2; }
[ -x "$LLAMA_SERVER_BIN" ]  || { echo "Missing llama-server binary: $LLAMA_SERVER_BIN" >&2; exit 2; }

source "$REPO_DIR/venv/bin/activate"

# --full: expand to all four tiers before passing remaining args to report.py
ARGS=()
for arg in "$@"; do
    if [ "$arg" = "--full" ]; then
        ARGS+=(--tiers fast,better,smart,edge)
    else
        ARGS+=("$arg")
    fi
done

python3 -m harness.report "${ARGS[@]}"
