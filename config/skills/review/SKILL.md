---
name: review
description: Review local changes, a branch, or a commit range and report evidence-backed findings in the conversation. Use when asked to review code, a diff, or a branch without GitLab, or invoked as "@review [target]".
compatibility: opencode
---

# Review local changes

Review a change set in the conversation. The current session hosts the flow, resolving the target and building a brief; the review runs in a fresh read-only `reviewer` subagent so it is independent of the author's session context. This flow never edits files, commits, pushes, or calls GitLab: findings are reported only.

## Input: `@review [target]`

| Target | Syntax | Change set |
|---|---|---|
| Uncommitted changes | `@review uncommitted` | staged, unstaged, and untracked files |
| Current branch vs base | `@review branch` | commits and diff from the base/default branch to `HEAD` |
| Explicit commit range | `@review <from>..<to>` or `<from>...<to>` | the commits and diff in that range |
| Specific paths | `@review <path>...` | uncommitted changes in those paths if any, otherwise branch-vs-base restricted to them |
| No argument | `@review` | uncommitted changes if present, otherwise the current branch against the default branch |

A path list may accompany `uncommitted`, `branch`, or a range to restrict the diff: append `-- <paths>`. A single commit `<rev>` reviews that commit against its parent, including root commits.

Requirement text supplied with the invocation, or present in the conversation for this task, belongs in the brief's `Requirement/spec` field. If the user points to a local spec or issue file, read it and include its contents verbatim; never fetch one over the network.

## Resolve the target (local git only)

Resolve everything from the current checkout; never fetch or use the network. Record the repo root, current branch, `HEAD`, and `git status --porcelain=v1 -uall`, including whether staged, unstaged, or untracked changes exist.

Resolve a base only for branch-vs-base targets: `branch`, no argument with no uncommitted changes, or a path list with no uncommitted changes in those paths. Use the target of `refs/remotes/origin/HEAD` as a full remote-tracking ref (keep `origin/`), otherwise prefer `origin/main`, then `origin/master`, then local `main`, then `master`. If the target needs a base and none resolves, stop and ask for a base or an explicit range.

Build the change set:
- **Uncommitted**: staged and unstaged diffs, plus untracked paths and their contents (they do not appear in `git diff`).
- **Branch vs base**: merge-base with the base, then commits, full diff, and changed files from that merge-base to `HEAD`.
- **Range `A..B`** / **`A...B`**: commits, full diff, and changed files for the range (for `A...B`, from the merge-base to `B`).
- **Single commit `<rev>`**: `git log -1 <rev>`, `git diff-tree --root --no-commit-id -p <rev>`, and `git diff-tree --root --no-commit-id --name-status -r <rev>`.

When the user passed `-- <paths>`, restrict the diff to those paths. If the result has no changed files and no commits, report `Nothing to review: <what was checked>` and stop without launching the reviewer.

## Assemble the brief

The reviewer can inspect files read-only but cannot edit, run commands, use GitLab, or spawn subagents. Everything it needs must be in the prompt:

- **Target and scope**: the invocation, resolved target, repo root, branch, `HEAD`, base/range, paths filter, and the exact git commands used.
- **Tree state**: full `git status --porcelain=v1 -uall` output.
- **Change set**: changed files (`--name-status`), commits (`git log --oneline`), and the complete diff verbatim, including untracked paths and contents.
- **Requirement/spec**: the supplied text verbatim, or `Requirement/spec: not supplied`.
- **Repo conventions**: contents of existing `AGENTS.md`, `CONTEXT.md`, ADRs (for example under `docs/architecture/`, `docs/adr/`, or `adr/`), and documented test/lint commands (from `CONTEXT.md`, `AGENTS.md`, `CONTRIBUTING*`, `Makefile`, `package.json`, `pyproject.toml`, and similar). Include only files that actually exist, verbatim; never invent conventions. Do not run tests — the reviewer has no shell, and the flow must leave the working tree unchanged.
- **Scope limits**: review the supplied change set only; surrounding files may be read for context, but anything outside what is supplied and readable must be marked unverified.

The reviewer owns the review criteria and report format.

## Delegate to the `reviewer` subagent

Launch one fresh `reviewer` subagent with the `subagent` tool (`agent: "reviewer"`), passing the assembled brief. Do not review in the host context or implement fixes; wait for the reviewer's report before replying.

## Verify and report

Do not relay the reviewer's report blindly. Verify every finding against the actual checkout and diff:

1. Open each cited file at the cited line and compare it with the quoted evidence.
2. Confirm the finding follows from the supplied change set, and that its classification and impact are accurate.
3. Drop findings not supported by the diff or file content, and correct wrong `file:line` references, classification, or impact. Say briefly which findings were dropped or corrected and why.
4. Report the reviewer's `What this change does` summary, `Conclusion`, `Verdict`, optional `Not checked` and `Lean` lines, and each surviving finding with its classification, `file:line`, evidence, impact, suggested fix, and verified/unverified notes. If nothing survived or the reviewer found none, say so plainly.

Never edit, stage, commit, checkout, reset, stash, push, or run `glab` during the flow: the working tree must stay unchanged, and findings are reported only.
