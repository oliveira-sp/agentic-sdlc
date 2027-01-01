---
name: review
description: Review local changes, a branch, or a commit range and report evidence-backed findings in the conversation. Use when asked to review code, a diff, or a branch without GitLab, or invoked as "@review [target]".
compatibility: opencode
---

# Review local changes

Review a change set and report evidence-backed findings in the conversation. An existing session hosts the flow; the review itself runs in a fresh, read-only `reviewer` subagent so it is independent of the author's session context. This skill never edits code, commits, pushes, or talks to GitLab: findings are reported only.

## Input: `@review [target]`

| Target | Syntax | Change set |
|---|---|---|
| Uncommitted changes | `@review uncommitted` | staged, unstaged, and untracked files |
| Current branch vs base | `@review branch` | commits and diff from the base/default branch to `HEAD` |
| Explicit commit range | `@review <from>..<to>` or `<from>...<to>` | the commits and diff in that range |
| Specific paths | `@review <path>...` | uncommitted changes in those paths if any, otherwise branch-vs-base restricted to them |
| No argument | `@review` | uncommitted changes if present, otherwise the current branch against the default branch |

A path list may accompany `uncommitted`, `branch`, or a range to restrict the diff: append `-- <paths>`. A single commit `<rev>` reviews that commit against its parent.

Requirement text supplied with the invocation, or present in the conversation for this task, belongs in the brief's `Requirement/spec` field. If the user points to a local spec or issue file, read it and include its contents verbatim; never fetch one over the network.

If the resolved change set is empty, report that plainly (`Nothing to review: <what was checked>`) and stop without launching the reviewer.

## Resolve the target (local git only)

Never call `glab`, GitLab, or any network command, and never fetch. All resolution and evidence come from the current checkout.

1. Confirm this is a git checkout (`git rev-parse --show-toplevel`) and record the repo root, branch (`git branch --show-current`), `HEAD` (`git rev-parse HEAD`), and tree state (`git status --porcelain=v1 -uall`).
2. Resolve the base/default branch locally: `git symbolic-ref --quiet --short refs/remotes/origin/HEAD` (strip the `origin/` prefix), otherwise the first of `main`, `master` that resolves as a local or remote-tracking ref. If no base resolves and the user gave no range, stop and ask for the base or range instead of guessing or fetching.
3. Build the change set with the commands below; append `-- <paths>` when the user passed paths.
   - **Uncommitted**: staged `git diff --cached`, unstaged `git diff`, and untracked `git ls-files --others --exclude-standard` (include untracked file contents — they do not appear in `git diff`). Also record `git diff --cached --name-status` and `git diff --name-status`.
   - **Branch vs base**: `MB=$(git merge-base <base> HEAD)`, commits `git log --oneline "$MB"..HEAD`, diff `git diff "$MB"..HEAD`, files `git diff --name-status "$MB"..HEAD`.
   - **Range `A..B`**: commits `git log --oneline A..B`, diff `git diff A..B`, files `git diff --name-status A..B`.
   - **Range `A...B`**: `MB=$(git merge-base A B)`, commits `git log --oneline "$MB"..B`, diff `git diff "$MB"..B`, files `git diff --name-status "$MB"..B`.
   - **Single commit `<rev>`**: commits `git log -1 <rev>`, diff `git diff <rev>^ <rev>` (or `git show --stat <rev>` for a root commit), files `git diff --name-status <rev>^ <rev>`.
4. If the change set has no changed files and no commits, report `Nothing to review: ...` and stop. Do not launch the reviewer.

## Assemble the brief

The `reviewer` subagent has read-only file inspection and nothing else: no shell, no GitLab, no subagents. Everything it needs must be in the prompt:

- **Target and scope**: the invocation, resolved target, repo root, branch, HEAD commit, base/range, paths filter if any, and the exact git commands used.
- **Tree state**: full `git status --porcelain=v1 -uall` output.
- **Change set**: changed files (`--name-status`), commits (`git log --oneline`), and the complete diff (staged, unstaged, and/or range) verbatim. Include untracked file paths and their contents.
- **Requirement/spec**: the task, issue text, plan, or acceptance criteria supplied with the invocation or present in the conversation, quoted verbatim; if the user points to a local spec or issue file, include its contents. Never fetch one. When none is available, write `Requirement/spec: not supplied`.
- **Repo conventions**: contents of existing `AGENTS.md`, `CONTEXT.md`, ADRs (for example under `docs/architecture/`, `docs/adr/`, or `adr/`), and documented test/lint commands (from `CONTEXT.md`, `AGENTS.md`, `CONTRIBUTING*`, `Makefile`, `package.json`, `pyproject.toml`, and similar). Include only files that actually exist, verbatim; never invent conventions. Do not run tests — the reviewer has no shell, and the flow must leave the working tree unchanged.
- **Scope limits**: review the supplied change set only; surrounding files may be read for context, but anything outside what is supplied and readable must be marked unverified.
- **Required report format** (below), verbatim.

## Review criteria

### Understand first

Before judging, read the diff **and** the code it touches: callers of changed functions, the functions it calls, its tests, and the README. Trace the data flow — where data enters, what is stored, what goes out. When a signature, return value, or behavior changes, grep every caller. Find the expected load in the repo (README, deploy config) and state the assumed load. Anything you cannot verify from the supplied change set or readable files must be marked unverified.

### Classify findings

Classify every finding as exactly one of:

- `[blocking]` — blocking problem: a correctness bug, security issue, data loss, broken build or test, or an unmet requirement of the change.
- `[non-blocking]` — non-blocking suggestion: an improvement, readability or maintainability concern, or a missing non-critical test.
- `[question]` — genuine question: the change cannot be judged without knowing the author's intent or context that is not present.

An unmet requirement is `[blocking]` only when a requirement/spec was supplied in the brief. If none was supplied, do not infer requirements or report an unmet requirement; use `[question]` when intent is genuinely unclear.

Every finding must be evidence-backed:

- Cite the exact `file:line` (or diff hunk) and quote the code or diff lines.
- Name a concrete case: a specific input or situation that leads to the stated wrong outcome. No concrete case, no finding. Re-read the cited lines before reporting to confirm the caller exists, the value can really be empty, or the code really is unused.
- Treat a limit marked with a `shortcut:` (or older `ponytail:`) comment that names the limit as a decision, not a finding, unless the expected load already crosses it.
- State the concrete impact: what breaks or is at risk, and for whom.
- Suggest the smallest fix that works, preferring fixes that delete code; never propose adding layers, frameworks, or config the problem does not need. The suggestion is report text only — the flow never edits code.
- Separate what was **verified** (read in the actual files/diff) from what could **not be verified** (for example code outside the supplied change set, or tests that could not be run because the reviewer has no shell). Never claim a command ran or a test passed unless the brief contains that output.
- Never invent defects, never pad the list, and never present uncertainty as fact. If the change set is clean, say so instead of manufacturing findings.

### What to look for

- **Bugs** — wrong result, crash, or missed edge cases such as empty, zero, last item, rounding, or time zones; a caller broken by the change; a fix applied in one caller while the shared function stays broken. Check values just below and just above a limit.
- **Safety and data loss** — injection, weak randomness, secrets, missing input checks, swallowed errors, writes made in the wrong order, or writes that need a transaction.
- **Scale and concurrency** — check-then-write races, work repeated in every process, unbounded memory or lists, a query per item, O(n²) work on large input, per-process state that must be shared.
- **Missing tests** — risky new logic (a branch, parser, money, security, data write, or bug fix) needs one good test, not coverage.
- **Meaningful speed problems** — big slowdowns are problems; small wins are suggestions.
- **Lean code** — delete dead code, unused options, and speculative features; reuse a helper the repo already has and name its path; use stdlib or native code instead of a new dependency; YAGNI — abstraction with one implementation, config nobody sets; merge near-copies that must change together; split a function doing unrelated jobs by job, never by line count.

### Anti-noise

- No style taste.
- No vague "consider" suggestions.
- No worries without a concrete case.

## Required report format (pass verbatim to the reviewer)

Report rules:

- Write the report in plain English: short sentences and everyday words, and explain a technical term the first time you use it.
- Number findings continuously. Order them `[blocking]` first, then `[non-blocking]`, then `[question]`.
- Set `Verdict:` to `Ship.` when there are no blocking findings, otherwise `Fix <numbers> first.` naming the blocking findings.
- State in `Impact:` what happens if the finding is left unfixed.
- When lean-code findings exist, end with `Lean: -<N> lines possible.`

```
What this change does: <two or three plain sentences in simple English describing what the change does>

Conclusion: <one or two sentences summarizing the review and whether blocking problems were found>
Verdict: <Ship. | Fix <numbers> first.>
Not checked: <optional: relevant surface that could not be verified; omit when nothing was missed>

Findings:
1. [blocking|non-blocking|question] <file>:<line> — <what is wrong or asked>
  Impact: <concrete consequence or risk, including what happens if the finding is left unfixed>
  Evidence: <quoted code, diff hunk, or supplied command output>
  Fix: <smallest fix that works>
  Verified: <what was confirmed from the supplied change set and files>
  Unverified: <what could not be confirmed and why>
```

When no findings were found:

```
What this change does: <two or three plain sentences in simple English>
Conclusion: <summary; include what was checked>
Verdict: Ship.
Not checked: <optional: relevant surface that could not be verified; omit when nothing was missed>
Findings: none
```

## Delegate to the `reviewer` subagent

Launch one fresh `reviewer` subagent with the `subagent` tool (`agent: "reviewer"`) and pass the assembled brief and the required report format verbatim.

- The host does not review the change in its own context and does not implement fixes.
- The reviewer cannot spawn subagents (nesting depth is one) and cannot run commands; it loads the `review` skill for these criteria and inspects files read-only.
- Wait for the reviewer's report before reporting anything to the user.

## Verify and report

Do not relay the reviewer's report blindly. Verify every finding against the actual checkout and diff:

1. Open each cited file at the cited line and compare it with the quoted evidence.
2. Confirm the finding really follows from the supplied change set, and that its classification and impact are accurate.
3. Drop findings that are not supported by the diff or file content, and correct wrong `file:line` references, classification, or impact. Note briefly which findings were dropped or corrected and why.
4. Report in the conversation:
   - the reviewer's `What this change does` summary, overall `Conclusion`, `Verdict`, optional `Not checked` line, and optional `Lean` line;
   - each surviving finding with its classification, `file:line`, evidence, impact, suggested fix, and what is verified vs unverified;
   - if nothing survived or the reviewer found nothing, say that plainly.

Never edit, stage, commit, checkout, reset, stash, push, or run `glab` while resolving, reviewing, or verifying: the working tree must be unchanged at the end. Findings are reported only; fixes happen outside this flow.
