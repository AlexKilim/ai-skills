---
name: dev-workflow
description: "The user's development workflow around Matt Pocock's spec flow: next command, ticket splitting, implementer models, hand-back review, /retro items, skill changes, delivery to the default branch. Use when the user asks to review or change a skill, when a grill session reaches shared understanding, while /to-tickets, /implement-spec, /implement or /retro runs, and when the user approves any merge into the default branch."
---

# Development workflow

The flow is Matt Pocock's user-invoked commands, used as published so their updates arrive on their own. This skill adds only what they leave to the project. The user types each command; the user is the gate between stages.

| Stage | Command |
|---|---|
| Interview | `/grill-with-docs` (or `/grill-me`) |
| Spec | `/to-spec` |
| Tickets | `/to-tickets` |
| Build | `/implement-spec` for a whole spec, `/implement` for one ticket |
| Review and delivery | this skill |
| Retrospective | `/retro`, only when the user invokes it; its items are carried out as below |

When a stage ends, name the next command to the user in one line.

Project specifics come from the root AGENTS.md or CLAUDE.md and docs/agents/: the tracker, labels, branch names, how work closes, and the test, build and smoke commands. Use the `gitea` skill (or the project's tracker skill) for every tracker call. Write commit and merge messages to a file and pass it with `git commit -F <file>` / `git merge -F <file>`, in your own commands and in every subagent prompt: Git for Windows' merge does not read `-F -`. End each with the session's commit trailer.

## Implementer models

When `/implement-spec` or `/implement` dispatches subagents, choose the model per ticket without asking the user. Choose by tier; the Claude column names the model for each tier in Claude Code. On another agent platform, map the tiers to its strongest model, its default model and its cheapest model.

| Tier | Claude | Tickets |
|---|---|---|
| Strong | Opus | Changes to a binary record layout and its readers, complex firmware C++ (algorithm, timing or concurrency changes), writing skills or docs that agents read, and every review: the hand-back review in the main session and the `code-review` subagents |
| Standard | Sonnet | Everything else: replay and analyzer changes that keep the format, Python, Qt Widgets, viewer pages, cross-language tickets, routine firmware C++, scripts, documentation, and fixes of the `code-review` findings |
| Light | Haiku | Read-only subagents: the exploration notes of `/implement-spec` step 2, codebase search, and summaries of logs or test output. Never for writing or reviewing code |

When a ticket could fit either tier, choose Standard: the escalation below catches the cases it cannot handle.

If a standard-tier implementer's hand-back fails review, send it back with higher reasoning effort (`high` in Claude Code); if it fails again, rerun the ticket on the strong tier.

Every implementer prompt names the integration branch and its current tip commit, and tells the implementer to reset its worktree onto that tip before any work: an isolated worktree can start from the default branch. The prompt asks for every check the project's AGENTS.md or CLAUDE.md names, whatever files the change touches: tests also read docs, READMEs and configs, so do not drop a check because the change looks unrelated to it. The prompt asks the report to map every acceptance item to the test or check that covers it.

Leave `ready-for-human` and untriaged tickets to the user. Small tweaks the user asks for after a review (a label, a colour) are done inline in the main session.

**Split by tier.** When `/to-tickets` splits a spec, let the tier table shape the tickets. If one ticket mixes work of different tiers, such as a binary format change together with reader updates, renames and a converter, split it so the strong-tier part is as small as its own tests allow and the rest goes to the standard tier. Such stages may share the integration branch and turn it fully green only at the last one; each stage's ticket says what is still red after it. Keep a ticket whole when all of it is one tier's work, or when a part could not be checked on its own. Every ticket names its implementer model.

**Done:** every ticket names its model, and no strong-tier ticket carries standard-tier work that could be checked on its own.

## Extension points

An extension point is the shared place later tickets plug new kinds into: a registry, a dispatch table, an enum with its switch, a list of pages. Shared test data (recordings, fixtures, golden files) is an extension point too: every test that reads it plugs into it.

- When `/to-tickets` splits a spec, the skeleton ticket builds every extension point in the shape all the kinds need (what each kind takes in, returns and shows), so each later ticket only adds its own entry. Each ticket names the extension points it touches. A ticket whose change makes shared test data out of date regenerates that data itself.
- When `/implement-spec` dispatches the frontier, tickets that touch one extension point run one after another, in ticket order; tickets on disjoint extension points run in parallel. A ticket that regenerates shared test data runs after the parallel tickets that read that data.

**Done:** every kind a later ticket adds fits the skeleton's extension points without changing them, and no two parallel implementers edit the same extension point. Shared test data is regenerated by the ticket that outdates it, once the tickets reading it are merged.

## Review each hand-back

Before merging a ticket, run `git merge-base --is-ancestor <integration tip named in its prompt> <ticket branch>`. If it fails, the ticket was built on another base: send it back to be reset onto the integration branch instead of merging it.

After a ticket is merged into the integration branch:

1. Read `git diff --ignore-cr-at-eol <before>..<merge>`. Line endings belong to the project's hook (pre-commit or equivalent); if the project has none, keep it for `/retro` as an item: add the hook.
2. Rerun the project's tests and build yourself. For a visible UI change, take a screenshot.
3. Send defects back to the implementer or fix small ones inline, then repeat this review.
4. Resolve the ticket the way the tracker doc says (by default a `## Результат` section with the merge commit and checks run).
5. Give the user the artifact to test, such as the executable path, with the deviations and doubts from the report.

**Done:** checks pass, the issue carries its result, and the user has the artifact.

## Retrospective items

When the user runs `/retro` at the end of a session, that session ends with the list of retro items: for each, what changes and in which file or skill. The items are carried out in a new session; offer the `close-session` handoff to carry the list there.

In the new session each item is one subagent with its own context, dispatched like a ticket: its model from the tier table, a prompt that names the base tip, and its own `retro/<topic>` branch. The main session dispatches, reviews each hand-back as above, and delivers each branch on approval.

**Done:** every item came back from its own subagent and passed review.

## Skill changes

These rules apply to every change of a skill, from a `/retro` item or a direct request, on top of `writing-for-agents`.

1. For a conflict, show the two instructions and a case where they require different actions. Propose which one wins and ask the user to settle any ambiguity.
2. Before editing, ask for confirmation of the proposed changes, and offer GitHub publication in the same question, once per batch.
3. Edit the skill's source repository, never the installed plugin copy. Check the case that prompted the change and a nearby case the rule must not affect.
4. After publishing, verify the remote revision, then the installed copy once the plugin has updated. If it has not updated yet, tell the user.

**Done:** both cases give the intended behavior, and the user knows whether the change is published and installed.

## Delivery

Deliver only on the user's explicit approval of this delivery; approval of an earlier merge does not carry over. These steps apply to every branch merged into the default branch, also a small one outside the spec flow; without issues, skip the tracker parts.

1. Merge the branch into the default branch with `--no-ff`; the message lists `Closes #N` for each delivered issue.
2. If the project has a test command that records the tested tree for its push hook, make the last full test run with that command, on the clean merge commit being pushed. Then push, `git fetch` and `git merge-base --is-ancestor <merge> <remote>/<default>`.
3. Delete the merged local branches with `git branch -d` and the implementers' worktrees without asking, right after the merge even if the push waits: the default branch holds their commits.
4. Close any delivered issue still open, and the parent when all its children are closed. Rewrite tracker links from the integration branch to the default branch (`gitea_api.py replace-text`).

**Done:** the remote default branch contains the merge, the issues read back closed with rewritten links, and no merged local branches or worktrees remain.
