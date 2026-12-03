# shellcheck shell=bash
# Shared settings for the Strix Halo (Ubuntu, ROCm-in-Docker) benchmarks.
# Every path is overridable so the scripts run on another machine without
# editing. Nothing here installs software or changes system configuration.

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLATFORM_DIR="$(cd "$HERE/.." && pwd)"
COMMON_DIR="$(cd "$PLATFORM_DIR/../../common" && pwd)"
RESULTS_DIR="${RESULTS_DIR:-$PLATFORM_DIR/results}"
MEASURE="python3 $COMMON_DIR/measure.py"

# Existing local assets (read-only mounts).
MODELS_DIR="${MODELS_DIR:-$HOME/models}"          # GGUF LLM files
COMFY_DIR="${COMFY_DIR:-}"                        # ComfyUI checkout incl. models/ (optional)
HF_DIR="${HF_DIR:-}"                              # HF cache with TTS/ASR weights (optional)

# Existing container images (built locally before this study; never pulled by these scripts).
# Set them to local image tags with the described contents; see REPORT.md §3 and §10.
LLAMA_IMAGE="${LLAMA_IMAGE:-}"            # llama.cpp ROCm build that includes llama-bench (study: b8651, ROCm 7.2.0)
LLAMA_NEXT_IMAGE="${LLAMA_NEXT_IMAGE:-}"  # newer llama.cpp ROCm llama-server (study: Nov 2026 build)
COMFY_IMAGE="${COMFY_IMAGE:-}"            # PyTorch 2.9.1 + ROCm 7.2.4 with ComfyUI requirements
TTS_IMAGE="${TTS_IMAGE:-}"                # PyTorch 2.9.1 + ROCm 7.2.4 with qwen-tts, faster-whisper, f5-tts

require() { for v in "$@"; do [[ -n "${!v}" ]] || { echo "set $v (see REPORT.md §10)" >&2; exit 2; }; done; }

# GPU passthrough for ROCm containers. Numeric GIDs because the image may not
# define a "render" group. --network none: benchmarks never reach the network.
_VIDEO_GID="$(getent group video | cut -d: -f3)"
_RENDER_GID="$(getent group render | cut -d: -f3)"
ROCM_GPU_ARGS=(--rm --device /dev/kfd --device /dev/dri
  --group-add "${_VIDEO_GID}" --group-add "${_RENDER_GID}"
  --security-opt seccomp=unconfined)
ROCM_DOCKER_ARGS=("${ROCM_GPU_ARGS[@]}" --network none)

image_id() { docker image inspect "$1" --format '{{.Id}}' 2>/dev/null; }
