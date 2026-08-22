#!/usr/bin/env python3
"""Install and verify the HorizonXI Bazzite workaround without root access."""

from __future__ import annotations

import argparse
import configparser
import os
import socket
import subprocess
import sys
from pathlib import Path


GAME_HOST = "play.horizonxi.com"
GAME_PORT = 54231
LAUNCHER_API_HOST = "api.horizonxi.com"
LAUNCHER_API_PORT = 443


def expand_path(value: str, base: Path) -> Path:
    expanded = os.path.expandvars(os.path.expanduser(value.strip()))
    path = Path(expanded)
    return path if path.is_absolute() else (base / path).resolve()


def read_config(path: Path) -> configparser.ConfigParser:
    parser = configparser.ConfigParser(interpolation=None)
    if path.is_file():
        with path.open(encoding="utf-8") as handle:
            parser.read_file(handle)
    return parser


def config_value(parser: configparser.ConfigParser, section: str, key: str) -> str:
    if parser.has_option(section, key):
        return parser.get(section, key).strip()
    return ""


def tcp_available(host: str, port: int) -> bool:
    try:
        with socket.create_connection((host, port), timeout=5):
            return True
    except OSError:
        return False


def choose_offline_queue(value: str) -> bool:
    normalized = value.strip().lower()
    if normalized in {"true", "yes", "1", "on"}:
        return True
    if normalized in {"false", "no", "0", "off"}:
        return False
    if normalized != "" and normalized != "auto":
        raise ValueError("offline_queue must be auto, true, or false")

    api_ok = tcp_available(LAUNCHER_API_HOST, LAUNCHER_API_PORT)
    game_ok = tcp_available(GAME_HOST, GAME_PORT)
    print(f"Launcher API endpoint: {'reachable' if api_ok else 'unreachable'}")
    print(f"Game endpoint: {'reachable' if game_ok else 'unreachable'}")
    if not api_ok and game_ok:
        print("Auto mode: enabling offline queue fallback.")
        return True
    print("Auto mode: keeping the normal launcher queue.")
    return False


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="INI configuration file; defaults to config/horizonxi.conf when present",
    )
    queue = parser.add_mutually_exclusive_group()
    queue.add_argument("--offline-queue", action="store_true")
    queue.add_argument("--no-offline-queue", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--launch", action="store_true", help="launch after install and verification")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    repo_root = Path(__file__).resolve().parents[1]
    default_config = repo_root / "config/horizonxi.conf"
    config_path = (args.config or default_config).expanduser().resolve()
    parser = read_config(config_path)

    horizon_value = config_value(parser, "paths", "horizon_root") or "~/Games/HorizonXI"
    horizon_root = expand_path(horizon_value, repo_root)
    prefix_root = expand_path(
        config_value(parser, "paths", "prefix_root") or str(horizon_root / "Prefix"),
        repo_root,
    )
    game_root = expand_path(
        config_value(parser, "paths", "game_root")
        or str(prefix_root / "pfx/drive_c/HorizonXI/Game"),
        repo_root,
    )
    launcher_root = expand_path(
        config_value(parser, "paths", "launcher_root") or str(horizon_root / "Launcher"),
        repo_root,
    )
    steam_root = expand_path(
        config_value(parser, "paths", "steam_root") or "~/.local/share/Steam",
        repo_root,
    )
    proton = expand_path(
        config_value(parser, "paths", "proton")
        or str(steam_root / "compatibilitytools.d/Proton-CachyOS Latest/proton"),
        repo_root,
    )

    if args.offline_queue:
        offline_queue = True
    elif args.no_offline_queue:
        offline_queue = False
    else:
        offline_queue = choose_offline_queue(config_value(parser, "options", "offline_queue") or "auto")

    print(f"Configuration: {config_path if config_path.is_file() else 'built in defaults'}")
    print(f"HorizonXI root: {horizon_root}")
    print(f"Game root: {game_root}")
    print(f"Launcher root: {launcher_root}")
    print(f"Proton: {proton}")
    print(f"Offline queue fallback: {'enabled' if offline_queue else 'disabled'}")

    if args.dry_run:
        return 0

    environment = os.environ.copy()
    environment.update(
        {
            "HORIZON_ROOT": str(horizon_root),
            "PREFIX_ROOT": str(prefix_root),
            "GAME_ROOT": str(game_root),
            "LAUNCHER_ROOT": str(launcher_root),
            "STEAM_ROOT": str(steam_root),
            "PROTON": str(proton),
        }
    )
    prepare = repo_root / "scripts/prepare_horizonxi_bazzite.sh"
    verify = repo_root / "scripts/verify_horizonxi.sh"
    prepare_command = [str(prepare)]
    if offline_queue:
        prepare_command.append("--offline-queue")

    subprocess.run(prepare_command, check=True, env=environment)
    subprocess.run([str(verify)], check=True, env=environment)

    if args.launch:
        launcher = repo_root / "scripts/launch_official_horizonxi.sh"
        subprocess.run([str(launcher)], check=True, env=environment)
    else:
        print("Installation and verification completed. Run launch_official_horizonxi.sh to start the launcher.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"error: {error}", file=sys.stderr)
        raise SystemExit(1)
