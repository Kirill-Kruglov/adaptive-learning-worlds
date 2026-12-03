#!/usr/bin/env bash
set -euo pipefail

readonly expected_pnpm="11.25.0"
script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
project_dir="$(cd -- "${script_dir}/.." && pwd)"

valid_toolchain() {
  local node_path="$1"
  local pnpm_path="$2"
  local node_major pnpm_version
  [[ -x "${node_path}" && -x "${pnpm_path}" ]] || return 1
  node_major="$("${node_path}" -p 'Number(process.versions.node.split(".")[0])' 2>/dev/null)" || return 1
  [[ "${node_major}" =~ ^[0-9]+$ ]] && (( node_major >= 24 )) || return 1
  pnpm_version="$(env PATH="$(dirname -- "${node_path}"):${PATH}" "${pnpm_path}" --version 2>/dev/null)" || return 1
  [[ "${pnpm_version}" == "${expected_pnpm}" ]]
}

node_path="$(command -v node || true)"
pnpm_path="$(command -v pnpm || true)"
toolchain_source="PATH"

if ! valid_toolchain "${node_path}" "${pnpm_path}"; then
  cache_base="${XDG_CACHE_HOME:-${HOME:-}/.cache}"
  runtime_root="${cache_base}/codex-runtimes/codex-primary-runtime/dependencies"
  node_path="${runtime_root}/node/bin/node"
  pnpm_path="${runtime_root}/bin/fallback/pnpm"
  toolchain_source="existing Codex runtime"
fi

if ! valid_toolchain "${node_path}" "${pnpm_path}"; then
  echo "Living World needs Node >=24 and pnpm ${expected_pnpm}." >&2
  echo "Neither PATH nor the existing user-local Codex runtime provides that pinned toolchain." >&2
  echo "No software was installed. Ask the owner before provisioning a toolchain." >&2
  exit 1
fi

cd -- "${project_dir}"
echo "Using ${toolchain_source}: $("${node_path}" --version), pnpm ${expected_pnpm}"
exec env PATH="$(dirname -- "${node_path}"):${PATH}" "${pnpm_path}" run start:lan
