#!/usr/bin/env python3
"""Apply the narrow, version guarded HorizonXI launcher workarounds."""

from __future__ import annotations

import argparse
import os
import shutil
import sys
import tempfile
from datetime import datetime
from pathlib import Path


MAIN_REPLACEMENTS = (
    ("use_interface_bypass = 0", "use_interface_bypass = 1", "Sandbox interface bypass"),
    ("autoclose   = 1", "autoclose   = 0", "Ashita autoclose"),
    ("script      = default.txt", "script      = empty-codex.txt", "minimal Ashita script"),
    (
        "c.ashita.polplugins.pivot||(c.ashita.polplugins.pivot=1)",
        "c.ashita.polplugins.pivot=0",
        "Pivot disable",
    ),
)

QUEUE_JOIN = (
    't.joinQueue=e=>r(void 0,void 0,void 0,function*(){const t=yield '
    'fetch("https://api.horizonxi.com/api/v1/launcher/queue/join",{method:"POST",'
    'headers:{"Content-Type":"application/json"},body:JSON.stringify({username:e})});'
    'if(!t.ok){const e=yield t.json();throw new Error(e.error||"Failed to join queue")}return '
    't.json()})'
)
QUEUE_OFFLINE = 't.joinQueue=e=>Promise.resolve({canProceed:!0,ticketId:"offline"})'

PROCEED_ONLINE = "n((0,f.setLaunching)()),yield(0,d.proceedWithTicket)(e);"
PROCEED_OFFLINE = "n((0,f.setLaunching)()),yield Promise.resolve();"

LOGIN_ONLINE = "catch(e){console.log(e)}"
LOGIN_OFFLINE = (
    'catch(e){A((0,d.storeCredentials)({username:r.username,password:r.password,'
    'remember:r.remember,otp:void 0})),A((0,d.login)({name:r.username,email:"",'
    'token:"local"})),A((0,d.setCharacters)([]))}'
)


def replace_once(data: str, old: str, new: str, label: str) -> tuple[str, bool]:
    """Replace one known bundle fragment, or accept the already patched form."""

    count = data.count(old)
    if count == 1:
        return data.replace(old, new), True
    if count == 0 and new in data:
        return data, False
    raise RuntimeError(f"expected exactly one {label} fragment, found {count}")


def atomic_write(path: Path, data: str) -> None:
    """Write a bundle atomically in the same directory."""

    fd, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temporary_path = Path(temporary_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            handle.write(data)
        shutil.copymode(path, temporary_path)
        os.replace(temporary_path, path)
    finally:
        temporary_path.unlink(missing_ok=True)


def backup(path: Path, destination: Path) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, destination)
    return destination


def patch_file(path: Path, replacements: tuple[tuple[str, str, str], ...]) -> bool:
    data = path.read_text(encoding="utf-8")
    changed = False
    for old, new, label in replacements:
        data, did_change = replace_once(data, old, new, label)
        changed = changed or did_change
    if changed:
        atomic_write(path, data)
    return changed


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--launcher-root",
        type=Path,
        default=Path.home() / "Games/HorizonXI/Launcher",
    )
    parser.add_argument(
        "--backup-root",
        type=Path,
        default=None,
        help="parent directory for a timestamped backup",
    )
    parser.add_argument(
        "--offline-queue",
        action="store_true",
        help="patch queue and login API failure paths for an unreachable launcher API",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = args.launcher_root.expanduser().resolve()
    main_bundle = root / "resources/app/.webpack/main/index.js"
    renderer_bundle = root / "resources/app/.webpack/renderer/main_window/index.js"

    if not main_bundle.is_file():
        raise RuntimeError(f"launcher main bundle not found: {main_bundle}")
    if args.offline_queue and not renderer_bundle.is_file():
        raise RuntimeError(f"launcher renderer bundle not found: {renderer_bundle}")

    main_replacements = MAIN_REPLACEMENTS
    main_data = main_bundle.read_text(encoding="utf-8")
    main_changed = False
    for old, new, label in main_replacements:
        main_data, changed = replace_once(main_data, old, new, label)
        main_changed = main_changed or changed

    renderer_data = None
    renderer_changed = False
    if args.offline_queue:
        renderer_data = renderer_bundle.read_text(encoding="utf-8")
        for old, new, label in (
            (QUEUE_JOIN, QUEUE_OFFLINE, "offline queue join"),
            (PROCEED_ONLINE, PROCEED_OFFLINE, "offline queue proceed"),
            (LOGIN_ONLINE, LOGIN_OFFLINE, "local login fallback"),
        ):
            renderer_data, changed = replace_once(renderer_data, old, new, label)
            renderer_changed = renderer_changed or changed

    if not main_changed and not renderer_changed:
        print("Launcher already contains the requested patch set.")
        return 0

    backup_parent = args.backup_root or root.parent / "Backup"
    stamp = datetime.now().strftime("bazzite-launcher-%Y%m%d-%H%M%S")
    backup_dir = backup_parent / stamp
    backup_dir.mkdir(parents=True, exist_ok=False)

    if main_changed:
        backup(main_bundle, backup_dir / "main.index.js.before")
        atomic_write(main_bundle, main_data)
    if renderer_changed and renderer_data is not None:
        backup(renderer_bundle, backup_dir / "renderer.index.js.before")
        atomic_write(renderer_bundle, renderer_data)

    print(f"Launcher backup: {backup_dir}")
    print(f"Patched main bundle: {main_changed}")
    print(f"Patched offline queue fallback: {renderer_changed}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, UnicodeError) as error:
        print(f"error: {error}", file=sys.stderr)
        raise SystemExit(1)
