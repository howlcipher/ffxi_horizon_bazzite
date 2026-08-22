# HorizonXI Bazzite diagnosis

## Result

The working installation reached the HorizonXI game and login screen through the official launcher using CachyOS Proton `11.0-100` and the existing prefix. The game was not reinstalled.

## Running log

| Hypothesis | Test | Result | Next action |
| --- | --- | --- | --- |
| DNS or TCP connectivity was broken | Native Python connection to `play.horizonxi.com:54231` | Connected | Inspect Wine, loader, and configuration behavior |
| Proton could not reach the game server | Packet capture during a Proton launch | TCP handshake and payload traffic in both directions | Inspect Sandbox and launcher generated settings |
| The game files were incomplete | Compared the known installation under `Prefix/pfx/drive_c/HorizonXI/Game` with the separate `Game.partial` directory | The real installation was present; `Game.partial` was not used | Inspect `sandbox.ini` |
| Sandbox interface detection was incompatible with Wine | Changed `use_interface_bypass` from `0` to `1` after backing up the file | Loader proceeded and Ashita Sandbox initialized successfully | Prevent the official launcher from regenerating `0` |
| Ashita default startup was exiting too early | Used a minimal script, `autoclose = 0`, and Pivot disabled | Ashita stayed alive and the game screen appeared | Patch the official launcher's generator |
| The launcher queue API blocked launch | Tested the HTTPS queue dependency separately | The affected host could not route to `api.horizonxi.com:443` while the game endpoint worked | Add an optional offline queue and local login fallback |

## Evidence from the successful run

The successful Ashita log showed:

```text
AshitaCore::Initialize | Starting initialization...
Loaded POL plugin: Sandbox - Version: 4.09
AshitaCore::Initialize | <End> [Status: Ok!]
```

The loader process received the server argument and runtime credentials from the launcher. The credentials are intentionally omitted from this document and all scripts.

## Why the original error was misleading

`mbedtls_net_connect failed` was reported by the Windows loader, but the network path itself was working. The loader was running with a Windows compatibility layer and a Sandbox configuration that expected valid native Windows PlayOnline interface identifiers. The interface bypass removes that dependency.

## Launcher patch scope

The main bundle patch changes only generated startup behavior:

1. `use_interface_bypass = 1`
2. `autoclose = 0`
3. `script = empty-codex.txt`
4. `pivot = 0`

The optional renderer patch changes only the queue and account API failure path. It is appropriate when the launcher's API is unreachable but the game server is reachable. It should be omitted when normal queue operation is available.
