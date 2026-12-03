#!/usr/bin/env bash
# LLM inference benchmarks on Strix Halo using EXISTING llama.cpp ROCm images
# and EXISTING GGUF files. Nothing is downloaded or installed.
#
#   ./bench_llm.sh                 # run the default model list
#   ./bench_llm.sh MODEL.gguf ...  # run selected files (mode auto: bench)
#   MODE=server ./bench_llm.sh MODEL.gguf
#
# Two methods:
#   bench  : llama-bench (b8651, ROCm 7.2.0) — pp512, tg128 at depth 0 and 4096, 3 reps
#   server : llama-server from the newer llama-next image + common/llama_server_bench.py
#            (for architectures the b8651 build cannot load, e.g. qwen35moe with MTP layers)
# Each run is wrapped by common/measure.py (peak GPU memory, power, temperature).
set -euo pipefail
source "$(dirname "$0")/env.sh"
OUT="$RESULTS_DIR/llm"; mkdir -p "$OUT"
REPS="${REPS:-3}"
PORT="${PORT:-18080}"
RUN_TIMEOUT="${RUN_TIMEOUT:-900}"   # seconds per model; a hung run is killed and recorded as failed
COOLDOWN="${COOLDOWN:-20}"          # seconds between models so the power/temperature baseline settles

# file                                              method
DEFAULT_MODELS=(
  "Llama-3.2-3B-Instruct-Q4_K_M.gguf                 bench"
  "gpt-oss-20b-Q4_K_M.gguf                           bench"
  "Qwen3-30B-A3B-Instruct-2507-Q4_K_M.gguf           bench"
  "gemma-4-26B-A4B-it-qat-UD-Q4_K_XL.gguf            bench"
  "GLM-4.7-Flash-Q6_K.gguf                           bench"
  "gemma-4-31B-it-Q4_K_M.gguf                        bench"
  "Qwen3-Next-80B-A3B-Thinking-Q4_K_M.gguf           bench"
  "Qwen3.6-35B-A3B-UD-Q4_K_M.gguf                    server"
  "Qwen3.6-27B-Q4_K_M.gguf                           server"
  "Qwen3.8-27B-UD-Q4_K_M.gguf                        server"
  "Qwen3-Next-80B-A3B-Thinking-Q4_K_M.gguf           server"
  "Qwen3-30B-A3B-Instruct-2507-Q4_K_M.gguf           server"
)

slug() { local s="${1%.gguf}"; echo "${s,,}"; }

inner_bench() {  # $1 model file, $2 output json
  local name="alw-bench-llm-$$"
  trap 'docker rm -f "$name" >/dev/null 2>&1 || true' RETURN
  timeout "$RUN_TIMEOUT" docker run --name "$name" "${ROCM_DOCKER_ARGS[@]}" -v "$MODELS_DIR:/models:ro" \
    --entrypoint /opt/llama.cpp/build/bin/llama-bench "$LLAMA_IMAGE" \
    -m "/models/$1" -ngl 99 -fa 1 -p 512 -n 128 -d 0,4096 -r "$REPS" -o json > "$2"
}

inner_server() {  # $1 model file, $2 output json
  local name="alw-bench-llm-$$"
  # Published on loopback only; the container gets no other port.
  docker run -d --name "$name" "${ROCM_GPU_ARGS[@]}" \
    -p "127.0.0.1:$PORT:8080" -v "$MODELS_DIR:/models:ro" "$LLAMA_NEXT_IMAGE" \
    -m "/models/$1" -ngl 99 -fa on -np 1 -c 8192 --host 0.0.0.0 --port 8080 >/dev/null
  trap 'docker rm -f "$name" >/dev/null 2>&1 || true' RETURN
  timeout "$RUN_TIMEOUT" python3 "$COMMON_DIR/llama_server_bench.py" --url "http://127.0.0.1:$PORT" --out "$2" \
    --prompt-tokens 512,4096 --gen-tokens 128 --reps "$REPS"
}

case "${1:-}" in
  --inner-bench) require LLAMA_IMAGE; inner_bench "$2" "$3"; exit ;;
  --inner-server) require LLAMA_NEXT_IMAGE; inner_server "$2" "$3"; exit ;;
esac

if [[ $# -gt 0 ]]; then
  LIST=(); for m in "$@"; do LIST+=("$m ${MODE:-bench}"); done
else
  LIST=("${DEFAULT_MODELS[@]}")
fi

{
  echo "llama_image=$LLAMA_IMAGE $(image_id "$LLAMA_IMAGE")"
  echo "llama_next_image=$LLAMA_NEXT_IMAGE $(image_id "$LLAMA_NEXT_IMAGE")"
} > "$OUT/images.txt"

for entry in "${LIST[@]}"; do
  read -r model method <<<"$entry"
  if [[ ! -f "$MODELS_DIR/$model" ]]; then echo "skip (missing): $model"; continue; fi
  s="$(slug "$model").$method"
  echo ">> $model [$method]"
  sleep "$COOLDOWN"
  $MEASURE --label "$model [$method]" --out "$OUT/$s.measure.json" -- \
    "$0" "--inner-$method" "$model" "$OUT/$s.json" || echo "   FAILED (see $OUT/$s.measure.json.log)"
done
