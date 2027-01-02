# Agentic SDLC

A prompt-driven toolkit for weaving AI agents into the software development
lifecycle. Instead of a fixed pipeline of roles, it packages reusable skills
and slash commands on top of an agentic coding tool, with human approval
checkpoints enforced in configuration.

## Philosophy

### Skills-first

Behavior lives in composable skills, not a roster of specialized roles. Each
skill bundles instructions for one capability and the triggers that fire it:

- `glab` — GitLab work through the `glab` CLI: issues, merge requests, pipelines
- `gitlab-notes` — writing rules for notes and comments on GitLab issues and MRs
- `tdd` — red-green-refactor and integration-test workflows
- `review` — review local changes, a branch, or a commit range through a read-only `reviewer` subagent
- `review-mr` — review a GitLab merge request with the `review` method and post verified findings as draft notes for the user to edit and submit in the GitLab UI
- `handoff` — compact a conversation into a handoff document
- `grilling` — stress-test a plan or decision, one question at a time
- `commit` — prepare a scoped Conventional Commit and confirm before committing
- `work-item` — deliver a GitLab work item end to end (fresh delivery, resume, or review follow-up) through a fresh `build` subagent

### Command-driven

Workflows are encoded as reusable slash commands: tools you invoke when useful,
not stages you must pass through. They stay consistent and auditable across
sessions.

### Minimal, read-only agents

Most work happens in the `build`, `plan`, and `explore` agents. The shipped
`build` override makes the implementation agent work like a human developer:
TDD-preferred, organized in logical units, with one small commit per unit
instead of one big commit at the end. A small number of purpose-built
subagents cover work that is risky-by-adjacency (scans of git, `$HOME`, or the
issue tracker) or needs a fresh, independent context (the `reviewer`), and they
are read-only. The `reviewer` has deny-by-default permissions and inspects
files read-only: no edits, no shell, no GitLab, no subagents.

Review any local change with `@review [target]` from an existing session: the
host gathers a local brief, including any requirement or spec supplied for the
task, delegates the review to a fresh read-only `reviewer` subagent, verifies
the findings against the diff, and reports numbered findings with an explicit
verdict in the conversation. No GitLab or merge request is required, and the
flow never edits, commits, or pushes.

Review a GitLab merge request with `@review-mr <mr-ref>`: the host fetches the merge request, its linked issue, existing review threads, and CI status read-only from GitLab, delegates the review to the same fresh `reviewer` subagent, verifies every finding, and posts them as GitLab draft notes with `glab mr note draft` — one summary and inline diff notes at exact positions in the latest diff version. Duplicate drafts are skipped on re-run, and the flow never publishes: the user edits and submits the pending review in the GitLab UI.

### Human-controlled

Commits and merges stay under human control. Commits go through the `commit`
skill's propose-confirm flow, including commits made by the `build` agent. The
`work-item` skill pushes the feature branch and creates or updates the merge
request directly. The machine-local `opencode.jsonc` (managed by chezmoi)
denies destructive git operations, force-push, default-branch push, merge, and
approve, and review and merge happen in the GitLab UI. The `review-mr` skill only creates draft notes; publishing the pending review stays a human action in the GitLab UI.

## What's here

Installable content lives in the `config/` payload folder, which maps 1:1 onto
the global opencode config directory (`~/.config/opencode`).

| Piece | Contents |
|---|---|
| **Skills** | `config/skills/` — `commit`, `glab`, `gitlab-notes`, `grilling`, `handoff`, `review`, `review-mr`, `tdd`, `work-item` |
| **Agents** | `config/agents/` — `build` (override: human-style implementation, `mode: all`), `commit` (message generation), `gitlab-context` (read-only GitLab context), `reviewer` (read-only code review) |
| **Bin** | `config/bin/` — helper scripts (`gcommit`) |

Repo documentation (not installed) lives at the top-level `docs/`:
architecture notes (`docs/architecture/`).

Machine-specific opencode configuration (`opencode.jsonc` — model selection,
permission rules, MCP servers) is **not** part of this repo; it is managed per
machine via chezmoi so work and personal setups can differ.

## Install / deploy

The `Makefile` syncs the payload into the global opencode config directory:

```sh
make install     # apply the sync
make dry-run     # show what would change, without touching anything
make status      # list payload files that differ or are not installed
make diff        # show line-by-line differences for payload files
```

This runs `rsync -a config/ "$(CONFIG_DIR)/"`, where `CONFIG_DIR` defaults to
`$XDG_CONFIG_HOME/opencode` (falling back to `~/.config/opencode`).
The sync is additive: it copies and overwrites payload files but never
deletes, so machine-local files that live alongside the installed content
(`opencode.jsonc`, `cli.json`, `service.json`, `node_modules/`,
`package.json`, `package-lock.json`, `gcommit.env`) are left untouched.
`opencode.jsonc` belongs to chezmoi. Files removed from `config/` remain in
the installed directory until deleted manually; `config/README.md` lists the
files retired so far.

`status` and `diff` are read-only viewers that compare files in the repository
payload against their installed counterparts. `diff` pages interactive output
through `less`, preserving colors and quitting automatically when it fits on
screen. Destination-only, machine-local files are intentionally not reported;
both commands exit successfully when differences are found.

Output follows Git conventions: `status` groups `new file:` and `modified:`
entries (or reports that there is nothing to install), and `diff` shows patches
with `diff --git` headers and `a/` / `b/` paths. The installed files are the
baseline (`a/`); repository payload files are the proposed result (`b/`), so
added lines show what `make install` would apply.

## Tests

```sh
python3 scripts/test-gcommit.py
python3 scripts/test-compare-payload.py
python3 scripts/test-config-payload.py
```

## Status

Early development. The skills, agents, and `gcommit` helper are implemented and
used daily. The command surface is being rebuilt one command at a time, and
this file documents only what exists.

## License

Apache License 2.0
