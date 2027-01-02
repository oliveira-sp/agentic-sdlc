# opencode config

The installed opencode configuration directory (`~/.config/opencode/`, or `$XDG_CONFIG_HOME/opencode/`): the global rules, skills, agents, and helper scripts loaded on this machine.

## Installed files

| Kind | Path | What it is |
|---|---|---|
| Rules | `AGENTS.md` | Global rules loaded in every session: the context canary and code-comment conventions. |
| Skills | `skills/` | Capabilities loaded on demand, each in `<name>/SKILL.md` with its own description and triggers. |
| Agents | `agents/` | Agent definitions layered over the built-in agents. |
| Scripts | `bin/` | Helper scripts for the terminal. |

### Skills

| Skill | What it does |
|---|---|
| `commit` | Shared commit-message rules, the snapshot script, and the propose-confirm-commit workflow. |
| `gitlab-notes` | Writing rules for notes and comments on GitLab issues, work items, and merge requests. |
| `glab` | GitLab work through the `glab` CLI: command discovery, target selection, and gotchas. |
| `grilling` | Stress-tests a plan or decision, one question at a time. |
| `handoff` | Compacts the current conversation into a handoff document. |
| `tdd` | Red-green-refactor and integration-test workflows. |
| `review` | Reviews local changes, a branch, or a commit range (or specific paths) through a fresh read-only `reviewer` subagent and reports numbered, evidence-backed findings with an explicit verdict in the conversation; no GitLab dependency. |
| `review-mr` | Reviews a GitLab merge request with the `review` method and `reviewer` subagent, then posts verified findings as GitLab draft notes (one summary plus inline diff notes at exact latest-version positions). Never publishes: the user edits and submits the pending review in the GitLab UI. Duplicate drafts are skipped on re-run. |
| `work-item` | Delivers a GitLab work item end to end — fresh delivery, resume, or review follow-up on its merge request — by delegating implementation to a fresh `build` subagent. |

### Agents

| Agent | Mode | What it does |
|---|---|---|
| `build` | `all` | Overrides the built-in implementation agent: TDD-preferred, logical units, one small commit per unit through the `commit` skill. Also runs as a subagent. |
| `commit` | (built-in) | Generates commit messages from the shared rules and a staged snapshot; pins no model or variant. |
| `gitlab-context` | `subagent` | Read-only GitLab context retrieval through `glab`, with deny-by-default permissions. |
| `reviewer` | `subagent` | Read-only code reviewer with deny-by-default permissions: file inspection (`read`, `glob`, `grep`) only; no edits, shell, GitLab, or subagents. Its prompt owns the review criteria and report format. |

### Scripts

| Script | What it does |
|---|---|
| `gcommit` | Interactive commit helper: generates a Conventional Commit message with OpenCode, then opens it in your editor for `git commit --edit`. |
| `oc-sessions.py` | Read-only analysis of the local OpenCode session database (`days`, `digest`, `show`). |

## Agent permissions

Agent-bound restrictions are declared in each agent's Markdown frontmatter as a `permissions:` list. Constrained subagents start with a deny-all rule (`action: "*"`, `resource: "*"`, `effect: deny`) and then allow only the minimal surface they need — for `reviewer`, read-only file inspection.

Machine-wide safety rules and host write allowances are not part of agent frontmatter: they stay in the machine-local `opencode.jsonc` managed by chezmoi. There is no merged permissions JSON.

## Machine-local config

### opencode.jsonc

`opencode.jsonc` (model selection, permission rules, MCP servers) is not part of this directory: it is managed per machine with chezmoi, so personal and work setups can differ.

The `work-item` skill requires permission rules in `opencode.jsonc` that allow non-force push of a feature branch and `glab mr create` / `glab mr update`, while keeping force-push, default-branch push, `glab mr merge*`, and `glab mr approve*` denied.

The `review-mr` skill requires permission rules in `opencode.jsonc` that allow the host to list and create draft notes (`glab mr note draft list*` and `glab mr note draft create*`) and to read merge requests, issues, threads, and CI, while keeping publishing or editing draft notes and published comments (`glab mr note draft publish*`, `glab mr note create*`) and merging or approving (`glab mr approve*`, `glab mr revoke*`, `glab mr merge*`) denied. Machine-local `opencode.jsonc` stays owned by chezmoi; the `reviewer` subagent's read-only permissions stay in its agent frontmatter.

### gcommit

`gcommit.env` (optional, same directory) is sourced by `bin/gcommit` for machine-local model selection.

- `GCOMMIT_AGENT`: selects the agent (defaults to `commit`). The script uses OpenCode's API and `jq` to resolve that agent's model in the current directory, then explicitly passes the full `provider/model#variant` reference to `opencode run`. This preserves variants such as `instruct` that can be lost when selecting only the agent. If the agent has no model, OpenCode's default applies.
- `GCOMMIT_MODEL`: overrides the agent model (e.g. `GCOMMIT_MODEL="provider/model#instruct"`) and skips the API lookup.
- `GCOMMIT_VARIANT`: when set, overrides the variant on that model reference; it requires either an explicit model or one configured on the agent.
- `GCOMMIT_RETRIES` / `GCOMMIT_RETRY_DELAY`: tune the generation retry loop.
- `GCOMMIT_DEBUG=1` (or `gcommit --debug`): prints the resolved model and the whole prompt to stderr before sending it, preserves OpenCode's stderr, and prints rejected responses. Debug output may contain sensitive repository data.

Response validation and retries:

- Failed commands, empty responses, and invalid messages all consume an attempt.
- The script requires exactly one `<commit_message>` block, with each delimiter on its own line. It extracts only that block's contents, tolerating commentary outside it, but rejects missing, duplicate, nested, or malformed envelopes and undelimited responses.
- It requires a Conventional Commit subject and rejects tool-call or reasoning markup, fenced blocks, control characters, and malformed body separation.
- If no valid response is produced, it exits without running Git's commit command. It never guesses which draft is final or repairs invalid message contents.
- Format failures add the specific rejection reason to the next prompt; command failures are reported separately.
- Every retry reuses the original snapshot.

Flags are consumed by the script; pass `--` to forward arguments that look like flags. The file is plain shell — quote values containing spaces.

## Commit tooling

### gcommit

`gcommit [context...]` is the interactive helper for the person committing. It reads the shared prompt file directly, adds the staged snapshot and optional context, and requests message-generation-only mode with one `<commit_message>` envelope. It validates the response, retries with the rejection reason, and then runs `git commit --edit -F -` so the message is reviewed in Git's editor.

### commit skill and agent

The `commit` skill supports agentic workflows, including the `build` agent. It defaults to changes already staged, stages additional changes only when explicitly scoped, proposes a Conventional Commit, and creates it only after user confirmation. It gathers a fresh snapshot after staging and never commits without explicit confirmation.

Both entry points use the same shared `commit` agent by default. Configure its desired `provider/model#variant` per machine in `opencode.jsonc`. `gcommit` needs shell permission to refresh the snapshot and run Git; a blanket deny-all agent rule blocks those steps. Neither entry point loads skills.

The shared Markdown agent supplies the system prompt without pinning a model or variant. Keep those machine-specific settings in `opencode.jsonc`, managed by chezmoi. A machine-local `system` override can replace the shared behavior, so avoid duplicating the agent prompt there. `GCOMMIT_AGENT` remains available for explicitly selecting a different agent.

## Retired payload files

Installation is additive, so files removed from the payload stay in this directory. Remove them once:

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
