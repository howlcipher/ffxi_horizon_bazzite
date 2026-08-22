#!/usr/bin/env bash
set -euo pipefail

horizon_root="${HORIZON_ROOT:-${HOME}/Games/HorizonXI}"
prefix_root="${PREFIX_ROOT:-${horizon_root}/Prefix}"
game_root="${GAME_ROOT:-${prefix_root}/pfx/drive_c/HorizonXI/Game}"
launcher_root="${LAUNCHER_ROOT:-${horizon_root}/Launcher}"
sandbox_ini="${game_root}/config/sandbox/sandbox.ini"
main_bundle="${launcher_root}/resources/app/.webpack/main/index.js"
renderer_bundle="${launcher_root}/resources/app/.webpack/renderer/main_window/index.js"

fail=0
check_file() {
    if [[ ! -f "$1" ]]; then
        printf 'FAIL missing file: %s\n' "$1"
        fail=1
    else
        printf 'OK file: %s\n' "$1"
    fi
}
check_marker() {
    local pattern=$1
    local file=$2
    local label=$3
    if rg -Fq -- "$pattern" "$file"; then
        printf 'OK %s\n' "$label"
    else
        printf 'WARN %s\n' "$label"
        fail=1
    fi
}

if [[ ! -d "${game_root}" || "${game_root}" == *Game.partial* ]]; then
    printf 'FAIL real Game directory is not selected: %s\n' "${game_root}"
    fail=1
fi

check_file "${sandbox_ini}"
check_file "${game_root}/empty-codex.txt"
check_file "${launcher_root}/HorizonXI-Launcher.exe"
check_file "${main_bundle}"

if [[ -f "${sandbox_ini}" ]]; then
    check_marker 'use_interface_bypass = 1' "${sandbox_ini}" 'Sandbox interface bypass enabled'
fi
if [[ -f "${main_bundle}" ]]; then
    check_marker 'autoclose   = 0' "${main_bundle}" 'launcher keeps Ashita open'
    check_marker 'script      = empty-codex.txt' "${main_bundle}" 'launcher uses minimal Ashita script'
    check_marker 'c.ashita.polplugins.pivot=0' "${main_bundle}" 'launcher disables Pivot'
fi

if [[ -f "${renderer_bundle}" ]]; then
    if rg -Fq -- 't.joinQueue=e=>Promise.resolve({canProceed:!0,ticketId:"offline"})' "${renderer_bundle}"; then
        printf 'INFO offline queue fallback is enabled\n'
    else
        printf 'INFO normal launcher queue path is enabled\n'
    fi
fi

if python3 - <<'PY'
import socket

try:
    with socket.create_connection(("play.horizonxi.com", 54231), timeout=5):
        pass
except OSError:
    raise SystemExit(1)
PY
then
    printf 'OK game endpoint play.horizonxi.com:54231\n'
else
    printf 'WARN game endpoint play.horizonxi.com:54231 is not reachable\n'
fi

if ((fail)); then
    printf '%s\n' 'Verification found a required local problem.'
    exit 1
fi
printf '%s\n' 'Verification passed.'
