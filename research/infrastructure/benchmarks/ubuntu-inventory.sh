#!/usr/bin/env bash
# Read-only inventory for the Issue #4 Ubuntu host.
set -eu

if [[ "$(uname -s)" != Linux || ! -r /etc/os-release ]]; then
    printf 'Run this inventory on the Ubuntu host.\n' >&2
    exit 1
fi

awk -F= '$1 == "PRETTY_NAME" || $1 == "VERSION_ID" {print}' /etc/os-release
uname -rm
awk -F ': ' '/^model name/ {print "CPU: " $2; exit}' /proc/cpuinfo
printf 'Logical CPUs visible to the process: %s\n' "$(nproc)"
awk '/^MemTotal:|^MemAvailable:/ {print}' /proc/meminfo
df -B1 --output=size,avail .

printf '\nAMD graphics and GPU-visible memory pools (bytes)\n'
if command -v lspci >/dev/null; then
    lspci -nnk -d 1002: | awk '
        /^[^[:space:]]/ {gpu = /VGA|Display controller|3D controller/; if (gpu) print}
        /^[[:space:]]/ && gpu && /Kernel driver in use/ {print}
    '
fi
for device in /sys/class/drm/card[0-9]*/device; do
    if [[ -r "$device/vendor" && "$(cat "$device/vendor")" == 0x1002 ]]; then
        printf '%s\n' "${device%/device}"
        for field in mem_info_vram_total mem_info_vram_used mem_info_gtt_total mem_info_gtt_used; do
            if [[ -r "$device/$field" ]]; then
                printf '%s %s\n' "$field" "$(cat "$device/$field")"
            fi
        done
    fi
done
for device in /dev/kfd /dev/dri/renderD*; do
    if [[ -e "$device" ]]; then
        printf '%s read=%s write=%s\n' "$device" "$(test -r "$device" && printf yes || printf no)" "$(test -w "$device" && printf yes || printf no)"
    fi
done

printf '\nRuntime evidence\n'
if command -v dpkg-query >/dev/null; then
    dpkg-query -W -f='${Package} ${Version} ${db:Status-Abbrev}\n' 2>/dev/null |
        awk '$3 == "ii" && $1 ~ /^(rocm|hip|hsa-rocr|amdgpu|miopen|migraphx)/ {print $1, $2}'
fi
if command -v rocminfo >/dev/null; then
    if rocminfo_output=$(rocminfo 2>/dev/null); then
        printf '%s\n' "$rocminfo_output" | awk '/^[[:space:]]*Name:[[:space:]]*gfx[[:xdigit:]]+/ {print "ROCm GPU target:", $2}'
    else
        printf 'rocminfo failed in this session\n'
    fi
fi
if command -v hipcc >/dev/null; then
    hipcc --version
fi

printf '\nCommand discovery\n'
for tool in amd-smi rocm-smi rocminfo hipcc python3 uv conda ollama llama-cli llama-bench lms vllm comfy ffmpeg ffprobe blender krita inkscape godot audacity piper espeak-ng whisper lmms fluidsynth; do
    if command -v "$tool" >/dev/null; then
        printf '%s\n' "$tool"
    fi
done

printf '\nKnown model locations (presence only)\n'
if [[ -n "${HOME:-}" ]]; then
    hf_location=${HF_HUB_CACHE:-${HF_HOME:-"$HOME/.cache/huggingface"}/hub}
    locations=(
        "${OLLAMA_MODELS:-"$HOME/.ollama/models"}"
        "$HOME/.lmstudio/models"
        "$hf_location"
        "${TORCH_HOME:-"$HOME/.cache/torch"}/hub/checkpoints"
        "$HOME/.cache/whisper"
    )
    labels=(Ollama LM-Studio Hugging-Face Torch-Hub Whisper)
    for index in "${!locations[@]}"; do
        if [[ -d "${locations[index]}" ]]; then
            printf '%s present\n' "${labels[index]}"
        fi
    done
fi
