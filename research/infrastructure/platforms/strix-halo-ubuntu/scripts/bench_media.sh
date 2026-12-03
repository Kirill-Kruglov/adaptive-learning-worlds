#!/usr/bin/env bash
# Illustration / animation / speech / audio-processing benchmarks on Strix Halo.
# Uses only EXISTING images, weights and host tools; nothing is downloaded.
#
#   COMFY_DIR=/path/to/ComfyUI HF_DIR=/path/to/hf-cache ./bench_media.sh [image|video|tts|ffmpeg ...]
#
# COMFY_DIR must contain models/ with the Qwen-Image-Edit-2511 and Wan2.1 files
# listed in REPORT.md and custom_nodes/ with ComfyUI-WanVideoWrapper, KJNodes and
# VideoHelperSuite. HF_DIR is a HF cache containing Qwen3-TTS-12Hz-1.7B-Base,
# faster-whisper-large-v3-turbo and whisper-small. Both are mounted read-only.
set -euo pipefail
source "$(dirname "$0")/env.sh"
WORK="${WORK:-${TMPDIR:-/tmp}/alw-bench-work}"; mkdir -p "$WORK"
STAGES=("$@"); [[ ${#STAGES[@]} -eq 0 ]] && STAGES=(image video tts ffmpeg)

need() { [[ -n "${!1}" && -d "${!1}" ]] || { echo "set $1 to an existing directory" >&2; exit 2; }; }

for st in "${STAGES[@]}"; do
  case "$st" in
    image|video)
      need COMFY_DIR; require COMFY_IMAGE
      OUT="$RESULTS_DIR/image"; mkdir -p "$OUT"
      echo "comfy_image=$COMFY_IMAGE $(image_id "$COMFY_IMAGE")" > "$OUT/images.txt"
      extra=(); [[ "$st" == video ]] && extra=(--warm-runs "${VIDEO_WARM_RUNS:-1}" --frames "${VIDEO_FRAMES:-33}")
      $MEASURE --label "comfy $st" --out "$OUT/$st.measure.json" -- \
        python3 "$HERE/bench_comfy.py" --stage "$st" --comfy-dir "$COMFY_DIR" --work "$WORK" \
        --out "$OUT" --image "$COMFY_IMAGE" "${extra[@]}" || echo "   $st FAILED"
      ;;
    tts)
      need HF_DIR; require TTS_IMAGE
      # TTS_VARIANT=default : MIOpen defaults, no persistent kernel cache (container is --rm)
      # TTS_VARIANT=fastfind: MIOPEN_FIND_MODE=FAST + MIOpen user DB / kernel cache on a scratch volume
      v="${TTS_VARIANT:-default}"
      OUT="$RESULTS_DIR/speech"; mkdir -p "$OUT" "$WORK/tts" "$WORK/miopen"
      echo "tts_image=$TTS_IMAGE $(image_id "$TTS_IMAGE")" > "$OUT/images.txt"
      mio=(); [[ "$v" == fastfind ]] && mio=(-e MIOPEN_FIND_MODE=FAST -e MIOPEN_USER_DB_PATH=/miopen
        -e MIOPEN_CUSTOM_CACHE_DIR=/miopen -v "$WORK/miopen:/miopen")
      $MEASURE --label "tts+asr ($v)" --out "$OUT/tts_asr.$v.measure.json" -- \
        docker run "${ROCM_DOCKER_ARGS[@]}" -e HF_HUB_OFFLINE=1 -e TRANSFORMERS_OFFLINE=1 \
          -e TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL=1 "${mio[@]}" \
          -v "$HF_DIR:/hf:ro" -v "$HERE:/s:ro" -v "$WORK/tts:/out" -w /out "$TTS_IMAGE" \
          /venv/qwen/bin/python /s/bench_tts.py /out || echo "   tts FAILED"
      cp "$WORK/tts/tts_asr.json" "$OUT/tts_asr.$v.json" 2>/dev/null || true
      ;;
    ffmpeg)
      # Host ffmpeg: encode 60 s of 1080p30 synthetic video (CPU x264 / SVT-AV1 vs VAAPI
      # hardware encoder) and EBU R128 loudness normalisation of a 60 s synthetic tone.
      OUT="$RESULTS_DIR/ffmpeg"; mkdir -p "$OUT"
      src="$WORK/src_1080p.y4m"
      ffmpeg -v error -y -f lavfi -i testsrc2=size=1920x1080:rate=30 -t 60 -pix_fmt yuv420p "$src"
      ffmpeg -version | head -1 > "$OUT/ffmpeg_version.txt"
      run() { local name="$1"; shift
        $MEASURE --label "ffmpeg $name" --out "$OUT/$name.measure.json" -- ffmpeg -v error -y -benchmark "$@" || echo "   $name FAILED"; }
      run x264_medium -i "$src" -c:v libx264 -preset medium -crf 20 "$WORK/x264.mp4"
      run svtav1_p8 -i "$src" -c:v libsvtav1 -preset 8 -crf 32 "$WORK/av1.mkv"
      run h264_vaapi -vaapi_device /dev/dri/renderD128 -i "$src" -vf format=nv12,hwupload -c:v h264_vaapi -qp 20 "$WORK/vaapi.mp4"
      run hevc_vaapi -vaapi_device /dev/dri/renderD128 -i "$src" -vf format=nv12,hwupload -c:v hevc_vaapi -qp 22 "$WORK/vaapi_hevc.mp4"
      run loudnorm_60s -f lavfi -i "sine=frequency=440:duration=60:sample_rate=48000" -af loudnorm=I=-16:TP=-1.5:LRA=11 "$WORK/norm.wav"
      ;;
    *) echo "unknown stage $st" >&2; exit 2 ;;
  esac
done
