# Agentic SDLC

A prompt-driven toolkit for weaving AI agents into the software development
lifecycle. It packages reusable **skills** and **slash commands** on top of
opencode, with human approval checkpoints enforced in configuration.

This file is auto-loaded into every opencode session in this repo. Read it
before exploring. For narrative docs, see `README.md` (what/install) and
`docs/architecture/framework.md` (architecture and decisions).

## Repo map

| Path | Role |
|---|---|
| `config/` | The installable **payload**. Maps 1:1 onto `~/.config/opencode` and ships to every machine via `make install`. Contains `AGENTS.md` (global rules), `skills/`, `agents/`, `bin/`. |
| `config/README.md` | Describes the payload and the install flow. |
| `docs/` | Not installed. `architecture/framework.md` (architecture + decisions). |
| `.opencode/` | Repo-local opencode bootstrap (`opencode.json`, runtime deps). Never synced by `make install`. |
| `Makefile` | `make install` / `make dry-run` — syncs `config/` into the global config dir. |

## Working conventions

- **Skills-first.** Behavior lives in composable skills (`config/skills/*`),
  not a roster of specialized roles. Each skill is instructions for one
  capability plus the triggers that fire it.
- **Command-driven.** Workflows are reusable slash commands
  (`config/commands/*.md`) — tools invoked when useful, not stages to pass
  through.
- **Minimal, read-only agents.** Most work uses the built-in `build`, `plan`,
  and `explore` agents. Read-only subagents are the rule for broad or
  sensitive scans.
- **Human-controlled.** Commits, pushes, and merges stay under explicit
  approval, enforced in machine-local `opencode.jsonc`, not by convention.

**Skill-vs-command rule:** a **skill** is description-driven guidance the model
can reach for (model-invokable, and often user-invokable too); a **command** is
a user-triggered `/name` workflow whose body is its prompt template.
User-triggered flows become commands; model discipline becomes skills.

## Install / sync model

`make install` runs `rsync -a config/ $(CONFIG_DIR)/`, where `CONFIG_DIR`
defaults to `$XDG_CONFIG_HOME/opencode`. The sync is additive, so config-dir
files absent from the payload are preserved: `opencode.jsonc`, `cli.json`,
`service.json`, `node_modules/`, `package.json`, `package-lock.json`,
`bun.lock`. `opencode.jsonc` (model selection, permission rules, MCP servers)
is machine-local and managed via chezmoi — never edit it through this repo.

## Safety surface

Machine-local `opencode.jsonc` permission rules gate the dangerous surface:

- Destructive git operations (`git reset --hard*`, `git restore*`,
  `git checkout --*`, `git clean*`) are **denied**.
- Pushes and merge request writes are restricted to the feature branch:
  force-push, default-branch push, `glab mr merge*`, and `glab mr approve*`
  are **denied**; `work-item` pushes only the feature branch and creates or
  updates the merge request directly, and review and merge happen in the
  GitLab UI.
- `git commit*` and `rm -rf*` are **ask** — explicit per-action approval; the
  `commit` skill always confirms before committing, including the `build`
  agent's commits.

Stage and propose freely: commits go through the `commit` skill's
propose-confirm flow, and the `work-item` skill pushes the feature branch and
creates or updates the merge request.

## Glossary

- **Tracer bullet** — a thin vertical slice through the system, chosen to
  de-risk and prove the wiring.
- **Blocking edge** — a hard dependency between two tickets, expressed as a
  `blocks` issue link, or as a `Blocked by: #<n>` line when linking is
  unavailable.

## Verifying changes

- `make dry-run` previews the payload sync without touching anything.
- OpenCode V2 applies `AGENTS.md` edits on the next prompt and reloads skill, command, and config changes without restarting; run `opencode reload` if a running session still shows stale config.
