---
name: close-session
description: Finish a development session on request («закрой сессию»), or pick up its saved local handoff when the user asks to resume interrupted work in a fresh session.
---

When resuming, read the local handoff described below. Match the user's task and worktree, compare the recorded revision and local edits with the current working copy, then continue from the verified state. If several tasks fit, offer one line per candidate. For a status request, report the saved state and any changes since. Mention notes of other worktrees and unmerged branches that touch the task's files. The remaining closeout steps apply when the user asks to finish the session.

Identify the task from the conversation, worktree and linked spec or ticket. Read its acceptance criteria and applicable project rules. Inspect HEAD, staged, unstaged and untracked changes. Review `git branch --no-merged <default>` and `git worktree list`; report an unmerged branch that changes the same files as a merge risk. Keep unrelated work, including other people's staged changes, intact. If several tasks were in scope, assess each separately.

Run the applicable checks on the version being delivered. Reuse earlier results when they cover that same version. Record agreed decisions and update the documentation affected by the delivered behavior. Follow the project's commit policy. Publish intermediate session notes only on the user's explicit request.

- **Ready.** When every acceptance criterion has evidence, inspect the exact proposed commit and commit the task's code and documentation if needed. Complete any required delivery steps before closing its ticket through the project's tracker workflow. Confirm the resulting state. Check tickets closed earlier in the session the same way and reopen any whose commit the delivery branch lacks. If delivery or closure fails, preserve the remaining step in a handoff.
- **Unfinished.** Keep the ticket open. Commit a coherent, independently verified part when it can be isolated and verified as committed. Leave experimental or inseparable changes in the current worktree. Save a local handoff even if there is already a partial commit.
- **Discussion or research.** Document an agreed project decision in its established location. Save outstanding questions and the next investigation step locally if work will continue. A completed discussion can end with a summary alone.

## Push at closeout

After committing, or if the delivery branch already has unpublished commits, push all its unpublished commits during closeout. Follow the project policy and the user's instructions. Use the project's designated delivery branch or the configured Git push destination. For a named branch with no configured destination and exactly one remote, push to the same branch name there and set its upstream.

Use a regular fast-forward push for the delivery branch and verify that the remote branch contains the intended commit. Push before closing the ticket. If there is no clear destination, report where the commits are saved locally. If a required push fails, keep the ticket open and record the pending push in the local handoff.

## Local handoff

Save active notes as Markdown files directly inside the handoff directory. For automatic SessionStart discovery, include a separate line `Worktree: <absolute worktree root>` using the output of `git rev-parse --show-toplevel`. Keep the rest of the note in the user's language. Earlier free-form notes can still be found manually when resuming.

Whenever a task needs a handoff, load Matt Pocock's `handoff/SKILL.md` from the active installation of `mattpocock/skills`. If unavailable locally, read the [upstream instructions on main](https://raw.githubusercontent.com/mattpocock/skills/main/skills/productivity/handoff/SKILL.md). Apply the loaded handoff procedure, including its current content requirements, to that task. Override its output destination with the path below and add the project-specific details to the same note. If both sources are unavailable, preserve the local task details and tell the user the upstream procedure could not be applied.

Resolve the shared Git directory with `git rev-parse --path-format=absolute --git-common-dir`. Store the note under its `agent-handoff/` directory, shared across the clone's worktrees. Use the ticket identity as the key, otherwise the worktree and branch (or detached HEAD). Use filesystem-safe keys. Distinguish simultaneous work on the same ticket in different worktrees. Before replacing a note, verify its task and worktree match and it has not changed since reading it. On a conflict, preserve both versions with a unique filename. Outside Git, use a unique local temporary file.

Add the task-specific details to that Markdown note in the user's language. Identify the ticket, branch, worktree and HEAD. Record which changes remain local, what was tested and on which revision or dirty working copy, the blocker, and the next concrete action with its verification command or criterion. On completion retire only the matching active note.

Report the outcome per task, commit IDs where applicable, checks and their limitations, ticket status, and the path to any handoff. Report a failure class seen in the session that no automated guard (pre-commit, CI, `.gitattributes`) catches, with a proposed guard. A fresh agent can resume from that path after comparing the recorded state with the current worktree.
