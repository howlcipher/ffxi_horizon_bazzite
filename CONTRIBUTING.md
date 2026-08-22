# Contributing

Contributions should keep the installer safe for existing game installations.

## Before submitting changes

Run:

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
python3 -B -c 'from pathlib import Path; [compile(p.read_text(), str(p), "exec") for p in Path("scripts").glob("*.py")]'
bash -n scripts/*.sh
git diff --check
```

Do not include a game installation, Wine prefix, launcher user data, logs, passwords, OTP values, or tokens. Configuration changes must be backed up and must reject `Game.partial`.
