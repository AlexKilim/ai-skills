---
name: feature-delivery
description: "Carry a feature from a settled design interview to merged, closed tickets: integration branch, spec and tracker tickets, implementation in background subagents, review, delivery. Use after grill-me, grill-with-docs or grilling reaches shared understanding, or when asked to implement ready tickets."
---

# Feature delivery

The main session orchestrates and reviews; background subagents implement. Keep the main session's context small: it holds the decisions, the ticket list and each hand-back, not the implementation.

Take project specifics from the root AGENTS.md or CLAUDE.md and docs/agents/: the tracker doc and triage labels, the spec folder, glossary and ADR locations, coding standards, and the test, build and smoke commands. Use the `gitea` skill (or the project's tracker skill) for every tracker call. Write commit and merge messages to a file and pass it with `git commit -F <file>` / `git merge -F <file>`; Git for Windows' merge does not read `-F -`. End each with the session's commit trailer.

When asked to implement existing ready tickets, start at step 4 on their integration branch, creating it as in step 2 if absent.

## 1. Interview

Run the interview with `grill-me`, `grill-with-docs` or `grilling`. Write glossary terms and ADRs as they settle (`domain-modeling`). Everything else waits for shared understanding.

**Done:** you restated the settled decisions as a list and the user confirmed it.

## 2. Integration branch

Create `integration/<slug>` from the up-to-date default branch. Commit the glossary and ADR changes and the spec, written in the project's spec folder.

**Done:** the branch holds those commits and the working tree is clean.

## 3. Tickets

Draft the breakdown as vertical slices and show it to the user as a numbered list: title, blocked by, what the ticket delivers, and the label it will get. Children an agent can do get `ready-for-agent`; firmware, hardware and manual steps get `ready-for-human`. Ask whether the granularity is right, whether each blocker genuinely gates its ticket, and whether any ticket should be merged or split. Revise until the user approves.

Then publish the spec as a parent issue and the approved children as child issues following the tracker doc, with acceptance checklists and dependencies as `Blocked by: #N`. List every child in the parent.

**Done:** the user approved the breakdown, every child is read back from the tracker with its label and blocker line, and the parent lists them all.

## 4. Implementation

Dispatch one background subagent per unblocked `ready-for-agent` ticket, with the prompt and model from [subagent prompt](references/subagent-prompt.md). Run tickets sequentially when one depends on another or they share the working tree; run them in parallel only with worktree isolation. Leave `ready-for-human` and untriaged tickets to the user. While a subagent runs, the main session waits or answers the user. Small tweaks the user asks for after review (a label, a colour) are done inline.

**Done:** every dispatched ticket has a reviewed hand-back (step 5); dispatch dependent tickets as their blockers pass review.

## 5. Review the hand-back

For each hand-back:

1. Confirm the reported merge commit is on the integration branch. Read `git diff --ignore-cr-at-eol <before>..<merge>` and run `git ls-files --eol` on the touched files: line endings match their previous state.
2. Rerun the project's tests and build yourself.
3. For a nontrivial diff, run the `code-review` skill against the project's CODING_STANDARDS.md and the ticket. For a visible UI change, take a screenshot.
4. Send defects back to the same subagent (SendMessage) or fix small ones inline, then repeat this review.
5. Append the result section the tracker doc defines (`## Результат` by default) to the issue: commit hashes and checks run. The issue stays open.
6. Give the user the artifact to test, such as the executable path, with the deviations and doubts from the report.

**Done:** checks pass, the issue carries its result section, and the user has the artifact.

## 6. Delivery

Deliver only on the user's explicit approval of this delivery; approval of an earlier merge does not carry over.

1. Merge the integration branch into the default branch with `--no-ff`; the message lists `Closes #N` for each delivered issue.
2. Push, then `git fetch` and `git merge-base --is-ancestor <merge> <remote>/<default>`.
3. Delete the merged local branches with `git branch -d`.
4. Close the delivered issues and the parent when all its children are closed. Rewrite tracker links from the integration branch to the default branch (`gitea_api.py replace-text`).

**Done:** the remote default branch contains the merge, the issues read back closed with rewritten links, and no merged local branches remain.

A retrospective (`retro`) follows only when the user invokes it.
