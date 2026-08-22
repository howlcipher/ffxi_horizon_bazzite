# HorizonXI on Bazzite

This repository contains the reproducible Bazzite setup used to run HorizonXI through the official Windows launcher with Proton.

The game files are not included. The scripts operate on an existing HorizonXI installation and never download or delete the game.

## What this fixes

The verified failure had two separate causes:

1. Ashita Sandbox generated a disabled PlayOnline interface bypass. Wine and Proton do not provide the Windows interface identifiers that this setting expects, so `horizon-loader.exe` reported `mbedtls_net_connect failed` even though the server was reachable.
2. The official launcher could not reach `https://api.horizonxi.com` from the affected Bazzite host. The game endpoint on TCP port `54231` was reachable, but the launcher stopped at its queue and login API.

The first fix is generally useful. The second is an optional offline queue fallback and should only be used when the queue API is unreachable while the game endpoint is reachable.

## Requirements

1. Bazzite or another Linux distribution with a working Steam Proton installation.
2. An existing HorizonXI game installation at the usual layout:

   ```text
   ~/Games/HorizonXI/Prefix/pfx/drive_c/HorizonXI/Game
   ```

3. The official launcher at:

   ```text
   ~/Games/HorizonXI/Launcher/HorizonXI-Launcher.exe
   ```

4. A Proton runtime. The scripts default to CachyOS Proton, and accept `PROTON` when another runtime is preferred.

The real game directory must be `Game`. Do not point `GAME_ROOT` at `Game.partial`.

## Quick start

From this repository:

```bash
./scripts/prepare_horizonxi_bazzite.sh
./scripts/verify_horizonxi.sh
./scripts/launch_official_horizonxi.sh
```

Then sign in through the launcher and select **Play Now**.

The launch wrapper exports these Proton variables for the official launcher:

```text
STEAM_COMPAT_CLIENT_INSTALL_PATH=$STEAM_ROOT
STEAM_COMPAT_DATA_PATH=$PREFIX_ROOT
WINEPREFIX=$PREFIX_ROOT/pfx
WINEDEBUG=-all
```

The launcher generates the loader command as `--server play.horizonxi.com` and supplies account values at runtime. No launch command in this repository contains a password or OTP.

## Install with the Python installer

The installer is intended for Bazzite users who want one command to configure and verify an existing installation. It does not require `sudo`, does not install system packages, and does not download the game.

1. Download or clone this repository.
2. Copy the example configuration:

   ```bash
   cp config/horizonxi.conf.example config/horizonxi.conf
   ```

3. Edit `config/horizonxi.conf` only if the default paths do not match. The configuration supports `~` and environment variables. Leave a path blank to use its default.
4. Run the installer:

   ```bash
   python3 scripts/install_horizonxi_bazzite.py
   ```

5. Start the official launcher:

   ```bash
   ./scripts/launch_official_horizonxi.sh
   ```

Use `--dry-run` to inspect resolved paths without changing anything. Use `--launch` to start the launcher automatically after setup and verification:

```bash
python3 scripts/install_horizonxi_bazzite.py --dry-run
python3 scripts/install_horizonxi_bazzite.py --launch
```

The example uses `offline_queue = auto`. Auto mode enables the queue fallback only when `api.horizonxi.com:443` is unreachable and `play.horizonxi.com:54231` is reachable. Override it with `offline_queue = true`, `offline_queue = false`, `--offline-queue`, or `--no-offline-queue`.

The installer prints the backup directories it creates. Never put account credentials in the configuration file.

If the launcher still stops because the queue API cannot be reached, apply the local fallback:

```bash
./scripts/prepare_horizonxi_bazzite.sh --offline-queue
./scripts/verify_horizonxi.sh
./scripts/launch_official_horizonxi.sh
```

The offline fallback does not bypass the game server login. It only lets the launcher continue to the loader when the separate launcher API is unavailable. The loader still authenticates against `play.horizonxi.com`.

## Nonstandard paths

Set these variables before running the scripts:

```bash
export HORIZON_ROOT="$HOME/Games/HorizonXI"
export PREFIX_ROOT="$HORIZON_ROOT/Prefix"
export GAME_ROOT="$PREFIX_ROOT/pfx/drive_c/HorizonXI/Game"
export LAUNCHER_ROOT="$HORIZON_ROOT/Launcher"
export STEAM_ROOT="$HOME/.local/share/Steam"
export PROTON="$STEAM_ROOT/compatibilitytools.d/Proton-CachyOS Latest/proton"
```

For example, GE Proton can be selected without editing the scripts:

```bash
PROTON="$HOME/.local/share/Steam/compatibilitytools.d/Proton-GE Latest/proton" \
  ./scripts/launch_official_horizonxi.sh
```

## What the setup changes

The setup script makes timestamped backups under `Backup/` inside the HorizonXI directory before changing configuration.

It applies these minimal changes:

1. Sets `use_interface_bypass = 1` in `config/sandbox/sandbox.ini`.
2. Ensures `empty-codex.txt` exists in the real game directory.
3. Patches the official launcher main bundle so generated Ashita configuration uses:
   `autoclose = 0`, `script = empty-codex.txt`, and Pivot disabled.
4. With `--offline-queue`, patches the renderer bundle to use a local queue ticket and to continue when launcher API login is unavailable.

No vcrun package, game DLL replacement, registry wipe, game reinstall, or full game download is required for the verified fix.

## Rollback

Every changed file is copied before it is edited. Use the backup directory printed by the setup script to restore the original files after closing HorizonXI and its launcher.

Do not restore a backup over a newer launcher installation without first checking that the backup matches the installed launcher version. The patcher is version guarded and refuses unknown bundle layouts.

## Useful diagnostics

```bash
python3 -c "import socket; s=socket.create_connection(('play.horizonxi.com',54231),5); print('CONNECTED'); s.close()"
```

That test checks the game endpoint only. The launcher queue and account API use HTTPS on port `443` and are a separate dependency.

See [docs/diagnosis.md](docs/diagnosis.md) for the evidence based root cause and [ai.md](ai.md) for safe maintenance instructions.

## Security notes

1. Never put a HorizonXI password, OTP, token, or personal account data in this repository.
2. The scripts do not accept or store credentials. Enter them into the launcher when it is running.
3. The optional local login fallback stores the credentials through the launcher's normal local storage so the launcher can hand them to the loader. It does not print them or place them in this repository.
4. Do not commit a live Proton prefix, generated `ashita.ini`, logs, or launcher user data.
