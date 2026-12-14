---
name: glab
description: Work with GitLab using the glab CLI — projects, issues, merge requests,
  pipelines, releases, and more. Use for any GitLab task.
compatibility: opencode
---

# GitLab via glab

All GitLab interaction goes through `glab`: never raw `curl`/HTTP requests,
GitLab web fetches, or other CLIs — including links the user pastes; resolve
those with `glab` instead of fetching the page.

Discover exact commands instead of guessing: run `glab --help` for command
groups, then `glab <group> --help` and `glab <group> <sub> --help` before
using any command or flag. Do this once per command per session, not per
call. Flags and subcommands come only from `--help` output — never from
memory; a remembered flag that is not listed does not exist. Read the whole
`--help`, including `FLAGS`: it comes last, after the description, so
`--help | head -N` hides exactly what you need to pick flags. If a command
prints its group's description instead of results, the subcommand does not
exist — glab shows the parent's help rather than failing.

For command syntax, note-body piping, and `glab api` field semantics, read
glab's bundled skill: `glab skills get glab` — it matches the running
binary's version.

Use a dedicated subcommand whenever one exists. `glab api` is a last resort:
use it only when no subcommand covers the task, and state the endpoint and
why no subcommand fit.

## Writing for GitLab

Before drafting, creating, or editing GitLab text, read and follow
[writing.md](writing.md). This applies to titles, descriptions, and comments
or notes on issues, work items, epics, and merge requests, including ad hoc
requests and text produced by other workflows.

Keep project templates and specialized workflow requirements, including
approval checkpoints. The writing guide does not authorize publishing or
expand the scope of the requested change.

## Command map

- Repos and projects: `glab repo` (list, view, search, contributors)
- Issues: `glab issue list|view|create|update|note|close|reopen|link`
- Other work items, incl. epics: `glab work-items create|list|update|delete`
  (EXPERIMENTAL; no `view` — read with `glab issue view`)
- Merge requests: `glab mr list|view|diff|note|approve|revoke`
- CI/CD: `glab ci list|status|get|trace`, `glab job`
- Metadata: `glab label`, `glab milestone`, `glab iteration`, `glab user`, `glab todo`
- Releases: `glab release list|view` — Search: `glab search`
- Last resort: `glab api <endpoint>` — only when no subcommand fits (see gotchas)

## Scope of change by intent

- Read-only question: never create, edit, close, delete, trigger, or retry anything.
- MR review: inspect, discuss (`glab mr note create`), and approve/revoke only
  on explicit request; never merge, rebase, close, or delete MRs here.
- Requested change: for issues and work items, make only the change the user
  asked for, on the confirmed target; verify success before retrying an
  ambiguous failure.
- Deletion and bulk changes: only on an explicit user request; say what will
  be affected before running.

## Gotchas

- `glab api` reads must be plain GETs: no fields, forms, or `--input` — they can
  flip the method to POST and mutate state.
- Never request secrets: avoid `glab auth status --show-token` and
  `glab ci get --with-variables`.
- Avoid `glab ci view`: it mutates jobs interactively; use non-interactive reads.
- `glab work-items` diverges from `glab issue`: no `view`, no `-A`/`--all`
  (use `--state all`), and the REST path `projects/:id/work_items/:iid` 404s
  on this GitLab — read with `glab issue view` or GraphQL.
- Sibling commands do not share flags; take each command's flags from its own
  `--help`.
- `--jq` requires `--output json`; `glab api` has no `--jq` at all (pipe to
  `jq`).
- Print `--output json` once before parsing it: `work-items list` returns
  `{"data":[…]}` with string `iid` and `workItemType.name`. Never
  `2>/dev/null` a read whose failure you need — an empty parse is not an
  empty result.
- glab 1.113.0 has no `glab mr commits`; use local git history or an API GET.
- glab 1.113.0 has no `glab api --jq` (pipe to `jq`), no `glab repo view
  --raw`, and no `glab group`: list a group's projects with
  `glab api "groups/<path>/projects?per_page=100"`.
- 401/403 from `glab api` usually means wrong host or missing token scope,
  not a bad endpoint. The default host is `glab config get host`
  (`gesrv46.secheron.net` here); do not pass `--hostname gitlab.com` unless
  a token exists for it.
- Never read tokens from glab's config (`~/.config/glab-cli/config.yml`) or
  shell-export them for curl/HTTP. If no subcommand and no read-only
  `glab api` GET covers the task, state the gap and stop.

Prefer the current repository unless the user specifies another. When the
target differs from the cwd repo, pass `-R group/namespace/repo` — without
it glab silently uses the cwd project. For a pasted GitLab URL, extract the
repo path and record ID and call `-R <repo> <id>`; do not pass raw URLs
where an ID is expected. Honor bash permission prompts; never use wrappers
or API calls to bypass them.
