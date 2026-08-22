# AI maintenance notes

## Scope

This project documents the Bazzite and Proton workaround for an existing HorizonXI installation. It is a configuration and launcher patch project. It is not a game distribution and must not contain the game, a Proton prefix, credentials, account tokens, or generated launcher state.

## Verified topology

```text
HORIZON_ROOT
  Prefix
    pfx
      drive_c/HorizonXI/Game
  Launcher/HorizonXI-Launcher.exe
```

The launcher runs through Proton with `STEAM_COMPAT_DATA_PATH` set to `Prefix` and `WINEPREFIX` set to `Prefix/pfx`.

## Invariants

1. `GAME_ROOT` must resolve to the real `Game` directory. `Game.partial` is not the game installation.
2. Never delete or replace the existing game installation.
3. Never expose or log usernames, passwords, OTP values, tokens, or generated command lines containing credentials.
4. Back up a file before changing it.
5. Do not patch an unknown launcher bundle. The patcher must fail closed when expected strings are absent or duplicated.
6. Keep launcher API behavior separate from game server behavior. A failure to reach `api.horizonxi.com` does not prove that `play.horizonxi.com:54231` is unavailable.
7. Prefer the official launcher path after patching. Steam and Faugus are launch containers, not separate fixes for the loader problem.

## Root cause

The loader error was misleading. Native Linux and Proton side packet captures showed a successful TCP handshake and bidirectional traffic to `66.85.159.114:54231`. The active Sandbox configuration nevertheless had `use_interface_bypass = 0`, which left the Windows PlayOnline interface identifiers unusable under Wine. Enabling the bypass allowed Ashita Sandbox to initialize and the loader to reach the game login screen.

The official launcher regenerated the broken value on every run. Its generated Ashita profile also enabled automatic closure and the full default script. A minimal profile with `autoclose = 0`, `empty-codex.txt`, and Pivot disabled remained alive long enough for the game screen to appear.

The affected host could not route to the launcher's HTTPS queue API, while the game endpoint worked. The renderer fallback is therefore conditional and should not be applied automatically to a machine whose queue API is working.

## Maintenance workflow

1. Read the current README and diagnosis record.
2. Inspect the target paths using environment variables. Never assume another machine uses `/var/home` or the same Proton directory.
3. Run `scripts/verify_horizonxi.sh` before changing anything.
4. Run `scripts/prepare_horizonxi_bazzite.sh` for the common Sandbox and Ashita fix.
5. Add `--offline-queue` only after confirming the launcher API is unreachable and the game endpoint is reachable.
6. Launch the official launcher and verify the Ashita log contains Sandbox initialization with status `Ok`.
7. If a launcher update changes the bundle layout, stop and update the version guarded patcher. Do not use broad regular expression replacements against minified JavaScript.

## Files and responsibilities

| Path | Responsibility |
| --- | --- |
| `README.md` | User facing setup and operating guide |
| `config/horizonxi.conf.example` | Portable path and queue configuration template |
| `scripts/install_horizonxi_bazzite.py` | Config driven installer and endpoint auto detection |
| `scripts/prepare_horizonxi_bazzite.sh` | Safe, backed up setup orchestration |
| `scripts/patch_official_launcher.py` | Version guarded main and optional renderer patching |
| `scripts/launch_official_horizonxi.sh` | Proton launch wrapper for the official launcher |
| `scripts/verify_horizonxi.sh` | Read only checks for paths, settings, and endpoints |
| `docs/diagnosis.md` | Evidence, hypotheses, tests, and results |
| `docs/architecture.md` | Launcher strategy tradeoffs |

## Expected generated settings

The official launcher should generate these safe values in its Ashita profile:

```ini
autoclose = 0
script = empty-codex.txt
sandbox = 1
pivot = 0
```

The loader receives `--server play.horizonxi.com` plus credentials supplied at runtime by the launcher. Credentials must never be written into project files or printed by diagnostics.
