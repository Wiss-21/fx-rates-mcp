"""Add fx-rates to Claude Desktop (makes a backup of your config first).

    .venv/bin/python add_to_claude_desktop.py            (run from this folder, then fully quit and reopen Claude Desktop)
Optional: --config <path> to edit a different config file (used for testing).
"""
import json, pathlib, shutil, sys, time

args = sys.argv[1:]
config = pathlib.Path.home() / "Library/Application Support/Claude/claude_desktop_config.json"
if "--config" in args:
    i = args.index("--config"); config = pathlib.Path(args[i + 1]); del args[i:i + 2]
if args:
    sys.exit(__doc__)
here = pathlib.Path(__file__).resolve().parent
cfg = json.loads(config.read_text()) if config.exists() else {}
if config.exists():
    backup = config.with_name(config.name + f".backup-{int(time.time())}")
    shutil.copy(config, backup); print("Backup saved:", backup)
cfg.setdefault("mcpServers", {})["fx-rates"] = {"command": sys.executable, "args": [str(here / "server.py")]}
config.parent.mkdir(parents=True, exist_ok=True)
config.write_text(json.dumps(cfg, indent=2))
print(f"Added 'fx-rates'. Using Python: {sys.executable}\nNow fully quit and reopen Claude Desktop.")
