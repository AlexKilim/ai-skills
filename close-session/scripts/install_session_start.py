"""Install the close-session SessionStart command for Claude Code and Codex."""

import json
from pathlib import Path
import shlex
import os
import subprocess
import sys
import tempfile


def install(path, command):
    config = json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else {}
    groups = config.setdefault("hooks", {}).setdefault("SessionStart", [])
    for group in groups:
        if group.get("matcher") == "startup|resume":
            for handler in group.get("hooks", []):
                if handler.get("statusMessage") == "Looking for close-session handoffs":
                    if handler.get("command") == command:
                        return
                    handler["command"] = command
                    break
            else:
                continue
            break
    else:
        groups.append({"matcher": "startup|resume", "hooks": [{
            "type": "command", "command": command,
            "statusMessage": "Looking for close-session handoffs",
        }]})
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     delete=False) as out:
        json.dump(config, out, ensure_ascii=False, indent=2)
        out.write("\n")
    os.replace(out.name, path)


if __name__ == "__main__":
    # Forward slashes also work when Claude launches commands through Git Bash.
    args = [Path(sys.executable).as_posix(), Path(__file__).resolve().with_name("session_start.py").as_posix()]
    command = subprocess.list2cmdline(args) if os.name == "nt" else shlex.join(args)
    install(Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "hooks.json", command)
    install(Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "settings.json", command)
