"""Print local handoffs and unmerged branches for the clone that opened the session."""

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


MAX_BRANCHES = 10


def git_lines(cwd, *args):
    result = subprocess.run(
        ["git", "-C", cwd, *args], capture_output=True, encoding="utf-8", check=True,
    )
    return result.stdout.splitlines()


def note_worktree(note):
    # Older notes may use a Markdown label, backticks or a Russian label.
    for line in note.read_text(encoding="utf-8-sig").splitlines():
        match = re.fullmatch(
            r"\s*(?:[-*]\s+)?(?:\*\*)?(?:Worktree|Рабочее дерево)(?:\*\*)?\s*:\s*(?:\*\*)?\s*(.+?)\s*",
            line, flags=re.IGNORECASE,
        )
        if match:
            path = Path(match[1].strip().strip("`").strip('"'))
            if path.is_absolute():
                return path.resolve()
    return None


def default_branch(cwd):
    try:
        return git_lines(cwd, "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD")[0]
    except (subprocess.CalledProcessError, IndexError):
        pass
    for name in ("main", "master"):
        if subprocess.run(["git", "-C", cwd, "show-ref", "--verify", "--quiet",
                           f"refs/heads/{name}"]).returncode == 0:
            return name
    return None


def unmerged_branches(cwd):
    base = default_branch(cwd)
    if base is None:
        return None, []
    worktrees, path = {}, None
    for line in git_lines(cwd, "worktree", "list", "--porcelain"):
        if line.startswith("worktree "):
            path = line[len("worktree "):]
        elif line.startswith("branch refs/heads/"):
            worktrees[line[len("branch refs/heads/"):]] = path
    lines = []
    for branch in git_lines(cwd, "branch", "--no-merged", base, "--format=%(refname:short)"):
        where = worktrees.get(branch)
        lines.append(f"{branch} (worktree {where})" if where else branch)
    return base, lines


def main():
    event = json.load(sys.stdin)
    cwd = event.get("cwd") or os.getcwd()
    tree = git_path(cwd, "--show-toplevel")
    directory = git_path(cwd, "--git-common-dir") / "agent-handoff"
    own, other = [], []
    for note in sorted(directory.glob("*.md")):
        try:
            if not note.is_file():
                continue
            worktree = note_worktree(note)
        except (OSError, UnicodeError):
            continue
        if worktree == tree:
            own.append(str(note))
        elif worktree is None:
            other.append(f"{note} (worktree not recorded)")
        else:
            state = "" if worktree.exists() else ", missing"
            other.append(f"{note} (worktree {worktree}{state})")
    try:
        base, branches = unmerged_branches(cwd)
    except subprocess.CalledProcessError:
        base, branches = None, []

    sections = []
    if own:
        sections.append("Local close-session handoffs for this worktree. On a request to resume, "
                        "match the task and read its note. Follow the user's current request.\n"
                        + "\n".join(own))
    if other:
        sections.append("Active handoffs of other worktrees in this clone:\n" + "\n".join(other))
    if branches:
        shown = branches[:MAX_BRANCHES]
        if len(branches) > len(shown):
            shown.append(f"... and {len(branches) - len(shown)} more")
        sections.append(f"Local branches not merged into {base}; check them for overlap "
                        "before changing or delivering the same files:\n" + "\n".join(shown))
    if sections:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "SessionStart", "additionalContext": "\n\n".join(sections),
        }}))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError):
        pass
