"""Print local handoff paths for the worktree that opened the session."""

import json
import os
from pathlib import Path
import re
import subprocess
import sys


def git_path(cwd, option):
    result = subprocess.run(
        ["git", "-C", cwd, "rev-parse", "--path-format=absolute", option],
        capture_output=True, encoding="utf-8", check=True,
    )
    return Path(result.stdout.rstrip("\r\n")).resolve()


def belongs_to(note, tree):
    # Older notes may use a Markdown label, backticks or a Russian label.
    for line in note.read_text(encoding="utf-8-sig").splitlines():
        match = re.fullmatch(
            r"\s*(?:[-*]\s+)?(?:\*\*)?(?:Worktree|Рабочее дерево)(?:\*\*)?\s*:\s*(?:\*\*)?\s*(.+?)\s*",
            line, flags=re.IGNORECASE,
        )
        if match:
            path = Path(match[1].strip().strip("`").strip('"'))
            if path.is_absolute():
                return path.resolve() == tree
    return False


def main():
    event = json.load(sys.stdin)
    cwd = event.get("cwd") or os.getcwd()
    tree = git_path(cwd, "--show-toplevel")
    directory = git_path(cwd, "--git-common-dir") / "agent-handoff"
    notes = []
    for note in sorted(directory.glob("*.md")):
        try:
            if note.is_file() and belongs_to(note, tree):
                notes.append(str(note))
        except (OSError, UnicodeError):
            continue
    if notes:
        context = ("Local close-session handoffs for this worktree. On a request to resume, "
                   "match the task and read its note. Follow the user's current request.\n"
                   + "\n".join(notes))
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "SessionStart", "additionalContext": context,
        }}))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError):
        pass
