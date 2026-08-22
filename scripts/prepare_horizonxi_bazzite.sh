#!/usr/bin/env bash
set -euo pipefail

usage() {
    printf '%s\n' \
        'Usage: prepare_horizonxi_bazzite.sh [--offline-queue]' \
        '  --offline-queue  patch the launcher when api.horizonxi.com is unreachable'
}

offline_queue=0
while (($#)); do
    case "$1" in
        --offline-queue)
            offline_queue=1
            ;;
        --help|-h)
            usage
            exit 0
            ;;
        *)
            usage >&2
            exit 2
            ;;
    esac
    shift
done

horizon_root="${HORIZON_ROOT:-${HOME}/Games/HorizonXI}"
prefix_root="${PREFIX_ROOT:-${horizon_root}/Prefix}"
game_root="${GAME_ROOT:-${prefix_root}/pfx/drive_c/HorizonXI/Game}"
launcher_root="${LAUNCHER_ROOT:-${horizon_root}/Launcher}"
sandbox_ini="${game_root}/config/sandbox/sandbox.ini"
backup_parent="${horizon_root}/Backup"

if [[ ! -d "${game_root}" ]]; then
    printf 'error: real game directory not found: %s\n' "${game_root}" >&2
    printf '%s\n' 'Do not use HorizonXI/Game.partial as GAME_ROOT.' >&2
    exit 1
fi
if [[ "${game_root}" == *Game.partial* ]]; then
    printf 'error: refusing to use Game.partial: %s\n' "${game_root}" >&2
    exit 1
fi
if [[ ! -f "${sandbox_ini}" ]]; then
    printf 'error: Sandbox configuration not found: %s\n' "${sandbox_ini}" >&2
    exit 1
fi

mkdir -p "${backup_parent}"
backup_dir=$(mktemp -d "${backup_parent}/bazzite-config-XXXXXX")
cp -p "${sandbox_ini}" "${backup_dir}/sandbox.ini.before"

python3 - "${sandbox_ini}" <<'PY'
from pathlib import Path
import re
import sys

path = Path(sys.argv[1])
data = path.read_text(encoding="utf-8")
updated, count = re.subn(
    r"(?m)^use_interface_bypass\s*=\s*[01]\s*$",
    "use_interface_bypass = 1",
    data,
    count=1,
)
if count != 1:
    raise SystemExit("error: expected one use_interface_bypass setting")
temporary = path.with_name(f".{path.name}.bazzite.tmp")
temporary.write_text(updated, encoding="utf-8")
temporary.replace(path)
PY

touch "${game_root}/empty-codex.txt"

patch_args=(
    --launcher-root "${launcher_root}"
    --backup-root "${backup_parent}"
)
if ((offline_queue)); then
    patch_args+=(--offline-queue)
fi
script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
python3 "${script_dir}/patch_official_launcher.py" "${patch_args[@]}"

printf 'Sandbox backup: %s\n' "${backup_dir}"
printf 'Prepared HorizonXI game root: %s\n' "${game_root}"
printf 'Offline queue fallback: %s\n' "$([[ ${offline_queue} == 1 ]] && echo enabled || echo disabled)"
