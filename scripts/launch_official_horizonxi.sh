#!/usr/bin/env bash
set -euo pipefail

horizon_root="${HORIZON_ROOT:-${HOME}/Games/HorizonXI}"
prefix_root="${PREFIX_ROOT:-${horizon_root}/Prefix}"
prefix="${WINEPREFIX:-${prefix_root}/pfx}"
launcher_root="${LAUNCHER_ROOT:-${horizon_root}/Launcher}"
steam_root="${STEAM_ROOT:-${HOME}/.local/share/Steam}"
proton="${PROTON:-${steam_root}/compatibilitytools.d/Proton-CachyOS Latest/proton}"
launcher="${launcher_root}/HorizonXI-Launcher.exe"

if [[ ! -x "${proton}" ]]; then
    printf 'error: Proton runtime not found or not executable: %s\n' "${proton}" >&2
    exit 1
fi
if [[ ! -f "${launcher}" ]]; then
    printf 'error: HorizonXI launcher not found: %s\n' "${launcher}" >&2
    exit 1
fi
if [[ ! -d "${prefix}" ]]; then
    printf 'error: Wine prefix not found: %s\n' "${prefix}" >&2
    exit 1
fi

cd "${launcher_root}"

wine_debug="${WINEDEBUG:--all}"
exec env \
    STEAM_COMPAT_CLIENT_INSTALL_PATH="${steam_root}" \
    STEAM_COMPAT_DATA_PATH="${prefix_root}" \
    WINEPREFIX="${prefix}" \
    WINEDEBUG="${wine_debug}" \
    "${proton}" run ./HorizonXI-Launcher.exe "$@"
