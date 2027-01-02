# Agentic SDLC Framework Architecture

## Overview

The Agentic SDLC Framework integrates AI agents into the software development
lifecycle through a prompt-driven toolkit rather than a fixed pipeline of
roles. Capabilities are packaged as reusable skills and slash commands on top
of an agentic coding tool, and safety-critical actions stay under human
approval, enforced in configuration.

The framework rests on four ideas:

- **Skills** — composable units of behavior, each with instructions and the
  triggers that fire it.
- **Commands** — slash commands that encode a workflow as a prompt, so it stays
  consistent and reproducible across sessions.
- **Agents** — the `build`, `plan`, and `explore` agents (with a shipped
  `build` override for human-style implementation), plus a small set of
  purpose-built read-only subagents for risky scans or fresh, independent
  context (the `reviewer`).
- **Human control** — approval checkpoints for commits and merges, with pushes
  restricted to the feature branch, backed by permission rules rather than
  convention.

There is no workflow state machine and no required artifact pipeline. Workflows
emerge from chaining commands; artifacts are the byproducts of those commands,
not a contract between phases.

## Skills

A skill is a directory of instructions that opens one capability. It names
what it does and when to trigger it:

- `glab` — GitLab work through the `glab` CLI and its command/safety guidance.
- `gitlab-notes` — note-writing rules for GitLab issues, work items, and merge requests (spines, voice, size-scaled rendering); descriptions belong to project/group templates.
- `tdd` — red-green-refactor, plus integration tests.
- `review` — target-agnostic code review of local changes, a branch, or a commit range. The host session resolves the target and builds a self-contained brief from local git, any supplied requirement/spec, and repo conventions, delegates the review to a fresh read-only `reviewer` subagent (which may run documented tests and linters), then verifies the findings against the actual diff and reports numbered findings with an explicit verdict in the conversation. The host-facing skill covers target resolution and delegation; the reviewer owns the review criteria and report format. It has no GitLab dependency and never edits, commits, or pushes.
- `handoff` — compacts the current conversation into a handoff document.
- `grilling` — stress-test a plan or decision with relentless questioning, one
  question at a time (most-unblocking first).
- `commit` — the shared commit-message rules, the staged snapshot script, and
  the propose-confirm-commit workflow.
- `work-item` — deliver a GitLab work item end to end (fresh delivery, resume, or review follow-up on its merge request): the hosting session does the Git and GitLab orchestration and delegates implementation to a fresh `build` subagent through the `subagent` tool, then verifies and pushes the feature branch and creates or updates the merge request.

Skills are the primitive; commands are how they get invoked in a workflow.

## Commands

A command encodes a workflow as a prompt with `$ARGUMENTS` for input. Commands
are tools to invoke when useful, not stages that must be passed through.

The command surface is being rebuilt one command at a time. Each command lands
with its own documentation here.

## Agents

Most work uses the `build`, `plan`, and `explore` agents. The payload ships
four agent definitions:

- `build` — overrides the built-in implementation agent to work like a human
  developer: TDD-preferred (loading the `tdd` skill for any testable change),
  organized in logical units, with one small commit per unit created through
  the `commit` skill rather than one big commit at the end. Its `mode` is `all`,
  so it runs both as the primary implementation agent and as the fresh
  subagent launched by `work-item`. The prompt references skills by name only,
  so it behaves the same in any repository.
- `commit` — generates commit messages from the shared rules and a staged
  snapshot, either as a single `<commit_message>` envelope or through an
  interactive propose-confirm workflow. It pins no model or variant.
- `gitlab-context` — gathers GitLab context (issues, merge requests,
  pipelines, releases, labels) through `glab` and reports it back. Its
  permission set is deny-all by default, opened only to read-only `glab`
  commands, local git reads, and file inspection; secret flags and mutating
  `glab api` calls are denied outright, so write attempts fail closed
  instead of prompting from inside the subagent.
- `reviewer` — reviews a supplied change set and reports evidence-backed
  findings, launched by the `review` skill. Its permission set is deny-all by
  default, opened only to read-only file inspection (`read`, `glob`, `grep`)
  and shell for documented tests, linters, and safe inspection; mutating,
  remote, destructive, and sensitive commands are denied after the shell
  allow. No edits, GitLab, or subagents. Its prompt is self-contained and owns
  the review criteria and report format, so it never loads the `review` skill.

Read-only subagents are the rule whenever the scope of a scan is broad or
close to sensitive data. Write work is left to the primary agent under user
confirmation.

Agent-bound restrictions live in the agent Markdown frontmatter under
`permissions:`, where constrained subagents start from a deny-all rule and open
only the minimal surface they need. Machine-wide safety rules and host write
allowances stay in the machine-local `opencode.jsonc` managed by chezmoi; there
is no merged permissions JSON.

## Human Control

The framework preserves human control over important decisions. In the
machine-local `opencode.jsonc` (managed per machine via chezmoi, not shipped
from this repo), permission rules gate the dangerous surface:

- Destructive git operations (`git reset --hard*`, `git restore*`,
  `git checkout --*`, `git clean*`) are **denied**.
- `git commit*` and `rm -rf*` are **ask** — require explicit per-action
  approval.
- The `commit` skill always confirms before committing.
- Pushes and merge request writes are restricted to the feature branch:
  force-push, default-branch push, `glab mr merge*`, and `glab mr approve*`
  are denied, and review and merge happen in the GitLab UI.

The framework may stage, propose commit messages, and prepare change sets, and
the `build` agent commits through the `commit` skill's propose-and-confirm
flow; the `git commit*` permission rule gates execution. The `work-item` skill
pushes the feature branch and creates or updates the merge request directly,
while force-push, default-branch push, merge, and approve stay denied. Review
and merge happen in the GitLab UI.

## Per-repo configuration

The `config/` payload ships all machinery (installed via `make install` into
the global opencode config dir). GitLab-backed commands and skills talk to
the tracker directly through `glab`, following the `glab` skill; `gitlab-notes` also guides notes drafted outside `glab`. Consuming repos need no additional configuration files.

## Architectural Decisions

1. **Capabilities over roles.** Skills and commands, not a roster of
   specialized agents. Keeps the toolkit small and avoids agent
   interchangeability machinery.
2. **Prompts, not state machines.** Workflows are command chains; there is no
   workflow state or execution directory to persist.
3. **Safety in configuration.** Approval is enforced by `opencode.jsonc`
   permission rules (machine-local, chezmoi-managed) and read-only subagents,
   not by convention.
4. **Human-in-the-loop by default.** Commits go through the `commit` skill's
   propose-and-confirm flow, including the `build` agent's, and merges stay
   under explicit approval. The `work-item` skill pushes the feature branch and
   creates or updates the merge request directly; force-push, default-branch
   push, merge, and approve stay denied, and review and merge happen in the
   GitLab UI.
5. **Agent-bound permissions in agent frontmatter.** Restrictions that belong
   to a specific subagent (such as the `reviewer`'s permission allowlist) live
   in `config/agents/<name>.md`; machine-wide safety and host write allowances
   remain in chezmoi-managed `opencode.jsonc`, with no merged permissions JSON.
6. **Review independent of GitLab.** The generic `review` skill covers local
   targets and runs the review in a fresh `reviewer` subagent; a separate
   `review-mr` adapter will reuse that method to post GitLab draft notes instead
   of coupling generic review to merge requests.
