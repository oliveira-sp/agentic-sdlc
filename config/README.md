# opencode config payload

This directory is installed into the global opencode config directory
(`~/.config/opencode/`, or `$XDG_CONFIG_HOME/opencode/`) by the `Makefile`
at the repository root (`make install`). It maps 1:1 onto that directory.

## What's installed

- **AGENTS.md** — global rules installed to the opencode config dir: the
  session canary plus the code-comment conventions
- **skills/** — behavior skills loaded as opencode skills: `glab`,
  `gitlab-notes` (note-writing rules for GitLab issues and MRs), `tdd`,
  `handoff`, `grilling`, and `commit` (shared message rules plus the
  `commit-context.sh` snapshot script)
- **agents/** — shared agent behavior; `commit.md` has no model or variant
  setting; `build.md` overrides the built-in `build` agent to implement like a
  human developer — TDD-preferred work in logical units with one small commit
  per unit. It orchestrates the `tdd` and `commit` skills by name and carries
  no message rules of its own, so it stays repo-agnostic and drift-free;
  `gitlab-context.md` is a deny-by-default read-only subagent for GitLab reads
- **bin/** — helper scripts: `gcommit`
- **commands/** — the command surface is being rebuilt; each command is added
  here as it lands

## Machine-local config

`opencode.jsonc` (model selection, permission rules, MCP servers) is **not**
part of this payload. It is managed per machine with chezmoi, so personal and
work setups can differ. `make install` never touches it. `AGENTS.md`, by
contrast, is part of this payload: global rules ship from this repo.

`gcommit.env` (optional, same directory) is sourced by `bin/gcommit` for
machine-local model selection. `GCOMMIT_AGENT` selects the agent (defaults to
`commit`). The script uses OpenCode's API and `jq` to resolve that agent's model
in the current directory, then explicitly passes the full `provider/model#variant`
reference to `opencode run`. This preserves variants such as `instruct` that
can be lost when selecting only the agent. If the agent has no model, OpenCode's
default applies.

`GCOMMIT_MODEL` overrides the agent model (e.g.
`GCOMMIT_MODEL="provider/model#instruct"`) and skips the API lookup.
`GCOMMIT_VARIANT`, when set, overrides the variant on that model reference;
it requires either an explicit model or one configured on the agent.
`GCOMMIT_RETRIES` / `GCOMMIT_RETRY_DELAY` tune the generation retry loop.
Failed commands, empty responses, and invalid messages all consume an attempt.
The script requires exactly one `<commit_message>` block, with each delimiter
on its own line. It extracts only that block's contents, tolerating commentary
outside it, but rejects missing, duplicate, nested, or malformed envelopes and
undelimited responses. It requires a Conventional Commit subject and rejects tool-call or
reasoning markup, fenced blocks, control characters, and malformed body
separation. If no valid response is produced, it exits without running Git's
commit command. It never guesses which draft is final or repairs invalid message
contents. Format failures add the specific rejection reason to the next prompt;
command failures are reported separately. Every retry reuses the original snapshot.
`GCOMMIT_DEBUG=1` (or `gcommit --debug`) prints the resolved model and the
whole prompt to stderr before sending it, preserves OpenCode's stderr, and
prints rejected responses. Debug output may contain sensitive repository data.
Flags are consumed by the script;
pass `--` to forward arguments that look like flags.
The file is plain shell — quote values containing spaces.
The sync never deletes, so the file is preserved across `make install`.

## How to use

1. Clone the repo and run `make install` (or `make dry-run` to preview).

## Commit tooling

`gcommit [context...]` is the interactive helper for the person committing. It
reads the shared prompt file directly, adds the staged snapshot and optional
context, and requests message-generation-only mode with one `<commit_message>`
envelope. It validates the response, retries with the rejection reason, and
then runs `git commit --edit -F -` so the message is reviewed in Git's editor.

The `commit` skill supports agentic workflows, including the `build` agent. It
defaults to changes already staged, stages additional changes only when
explicitly scoped, proposes a Conventional Commit, and creates it only after
user confirmation. It gathers a fresh snapshot after staging and never commits
without explicit confirmation.

Both entry points use the same shared `commit` agent by default. Configure its
desired `provider/model#variant` per machine in `opencode.jsonc`. `gcommit`
needs shell permission to refresh the snapshot and run Git; a blanket deny-all
agent rule blocks those steps. Neither entry point loads skills.

The shared Markdown agent supplies the system prompt without pinning a model or
variant. Keep those machine-specific settings in `opencode.jsonc`, managed by
chezmoi. A machine-local `system` override can replace the shared behavior, so
avoid duplicating the agent prompt there. `GCOMMIT_AGENT` remains available for
explicitly selecting a different agent.

Run the isolated script tests from the repository root with
`python3 scripts/test-gcommit.py`. They mock OpenCode and Git, including the
commit command, and do not contact a provider or create real commits.

## Retired payload files

`make install` is additive, so files removed from `config/` stay installed.
Remove them once after updating:

```sh
cfg="${XDG_CONFIG_HOME:-$HOME/.config}/opencode"
rm -- "$cfg/commands/commit.md" \
      "$cfg/commands/handoff.md" \
      "$cfg/commands/project-discover.md" \
      "$cfg/commands/chezmoi/add.md" \
      "$cfg/commands/chezmoi/status.md" \
      "$cfg/commands/commit-propose.md" \
      "$cfg/skills/glab/writing.md"
rm -r -- "$cfg/skills/chezmoi" "$cfg/skills/code-review"
```
