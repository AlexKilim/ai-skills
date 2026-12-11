# Subagent prompt

The subagent starts cold: it knows only what the prompt says. Write every item below into it; settled decisions travel verbatim, because a paraphrase invites the subagent to re-derive them.

## Checklist

- **Ticket:** number and title, and the instruction to read the issue through the tracker skill or the text pasted in.
- **Spec:** its path and the sections that apply to this ticket.
- **Decisions:** every settled decision that bears on the ticket, quoted verbatim, marked "settled, do not re-open". Include the user's review remarks on earlier tickets that apply.
- **Style:** pointers to the project's coding standards, the relevant style skills and the files to imitate.
- **Branch:** `ticket/<n>-<slug>` from the current integration branch, named explicitly.
- **Method:** build the ticket test-first with the `tdd` skill wherever its behaviour is reachable through an existing test seam (pure logic, parsers, analyzers, replay); name the seam. Layout-only UI and documentation changes rely on the checks and the smoke test instead.
- **Checks:** the project's test, build and smoke commands, with their working directory, and which must pass before the merge.
- **Line endings:** preserve each file's existing line endings; new files LF unless the project says otherwise; check with `git ls-files --eol` before committing.
- **Commits:** messages written to a file and passed with `git commit -F <file>` and `git merge -F <file>` (Git for Windows' merge does not read `-F -`), ending with the session's commit trailer.
- **Hand-back:** merge the ticket branch into the integration branch with `git merge --no-ff`. The subagent works only on its ticket branch and the integration branch: no push, no default branch, no tracker writes.
- **Report fields:** merge commit hash; files changed; test and build results; deviations from the ticket or spec and why; doubts and open questions; notes for dependent tickets.

## Model

Choose per ticket without asking the user.

| Model | Tickets |
|---|---|
| Opus | Subtle C++ or Qt, cross-language changes, binary format or replay work, verification-heavy tickets, and writing skills or docs that agents read |
| Sonnet | Routine Python, scripts and documentation edits |
| Haiku | Not used for code |
