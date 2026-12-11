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
| `config/` | The installable **payload**. Maps 1:1 onto `~/.config/opencode` and ships to every machine via `make install`. Contains `AGENTS.md` (global rules), `skills/`, `commands/`, `bin/`. |
| `config/README.md` | Describes the payload and the install flow. |
| `docs/` | Not installed. `architecture/framework.md` (architecture + ADs), `agents/{domain,issue-tracker}.md` (per-repo conventions the toolkit reads), `sdr-engineering-skills.md` / `srs-engineering-skills.md` (specs). |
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

**Skill-vs-command rule** (from `docs/sdr-engineering-skills.md`): a **skill**
is description-driven guidance the model can reach for (model-invokable, and
often user-invokable too); a **command** is a user-triggered `/name` workflow
whose body is its prompt template. User-triggered flows become commands;
model discipline becomes skills.

## Install / sync model

`make install` runs `rsync -a config/ $(CONFIG_DIR)/`, where `CONFIG_DIR`
defaults to `$XDG_CONFIG_HOME/opencode`. The sync is additive, so config-dir
files absent from the payload are preserved: `opencode.jsonc`, `cli.json`,
`service.json`, `node_modules/`, `package.json`, `package-lock.json`,
`bun.lock`. `opencode.jsonc` (model selection, permission rules, MCP servers)
is machine-local and managed via chezmoi — never edit it through this repo.

## Safety surface

Machine-local `opencode.jsonc` permission rules gate the dangerous surface:

- `git push*`, `git reset --hard*`, `git restore*`, `git checkout --*`,
  `git clean*` are **denied**.
- `git commit*` and `rm -rf*` are **ask** — explicit per-action approval.
- The `commit` command always confirms before committing.

Stage and propose freely, but committing and pushing are human decisions.

## Implemented vs aspirational

The following are referenced in `README.md` and `docs/architecture/framework.md`
but are **not implemented** (no files exist): `config/agents/` (the
`chezmoi-commit-prep` / `chezmoi-discover` subagents), `setup-engineering`,
`chezmoi/audit`, `chezmoi/stage`. Do not assume they exist or that
`docs/agents/*.md` has been scaffolded into a consuming repo.

Implemented today: skills `chezmoi`, `code-review`, `commit`, `grill-me`,
`grilling`, `handoff`, `tdd`; commands `commit`, `commit-propose`,
`project-discover`, `to-spec`, `to-tickets`, `chezmoi/add`, `chezmoi/status`;
helper `config/bin/gcommit`.

## Glossary

- **Tracer bullet** — a thin vertical slice through the system, chosen to
  de-risk and prove the wiring.
- **`ready-for-agent`** — the GitLab label applied to issues published for
  agent consumption (`to-spec`, `to-tickets`).
- **Blocking edge** — expressed as `glab issue link --link-type blocks`, or a
  `Blocked by: #<n>` fallback line when linking is unavailable.
- **`docs/agents/domain.md`** — per-repo convention: agents read root
  `CONTEXT.md` (or `CONTEXT-MAP.md`) and `docs/adr/` before exploring; absent
  files are skipped silently.
- **`docs/agents/issue-tracker.md`** — per-repo tracker conventions
  (GitLab via `glab` by default); commands read it at runtime.

## Verifying changes

- `make dry-run` previews the payload sync without touching anything.
- opencode loads config, skills, and command files **only at startup** — hint
  csv after adding or editing them, otherwise the running session keeps the old
  config.
