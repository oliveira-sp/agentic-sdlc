---
name: chezmoi
description: How to use the chezmoi CLI for dotfiles management: source repo and path mapping, status semantics, add flags, discovery of unmanaged and edited configs, and the add -> commit skill workflow. Use for any chezmoi task, including the /chezmoi/* commands.
---

# Chezmoi

Chezmoi manages dotfiles from a source tree (usually `~/.local/share/chezmoi`)
tracked in Git; deployed files in `$HOME` are rendered from that tree and may
differ from it.

## Source repo and path mapping

    chezmoi source-path

Source files use prefixes that do NOT match deployed paths:

| Prefix / marker | Meaning |
| --------------- | ------- |
| `dot_` | hidden file/dir in `$HOME` (`dot_zshrc` -> `~/.zshrc`) |
| `private_` | restrictive mode 0600 (`private_dot_ssh`) |
| `executable_` | executable mode 0755 |
| `symlink_` | content is the symlink target |
| `run_` | run-once / run-always script |
| `.tmpl` | Go template, never deployed verbatim |
| `.chezmoiignore` etc. | metadata, not deployed |

Map source -> target: `chezmoi target-path <source-relative-path>`
Map target -> source: `chezmoi source-path ~/<target>`

## Status semantics

`chezmoi status` shows target-relative paths, two columns:
- first: difference between the last state written by chezmoi and the deployed file
- second: difference between the deployed file and the target state (`chezmoi apply` would change)

`chezmoi diff` shows what apply would change; run per target if large.

Distinguish:
- **Git-pending**: uncommitted changes in the source repo (would be committed)
- **Deployment-pending**: source differs from deployed; committing does NOT deploy

## Adding files

    chezmoi add <target>

Flags:
- `--recursive` — add directories recursively
- `--exact` — manage a directory exactly (use with `--recursive`)
- `--template` — render as a template; offer when content is machine-specific (paths, hostname)
- `--encrypt` — encrypt the file (for secrets; requires encryption configured)
- `--create` — add files that should exist, irrespective of contents

Never `chezmoi add` suspicious/secret files without `--encrypt` and explicit
user confirmation.

### Re-capture an edited file

A file already managed by chezmoi but edited directly in `$HOME` (for example a
config you tweaked in place) is re-added with the same bare command:

    chezmoi add <target>

There is no "re-add" special case: `chezmoi add` overwrites the source entry
with the current deployed content. This is the default flow when a
deployment-pending file appears in the scan and is selected.

## Discovery (scan)

`scripts/chezmoi-scan.sh` (read-only) renders the current state in one pass:

- `chezmoi unmanaged` — targets in `$HOME` not present in the source state
- `chezmoi status` — managed targets whose deployed content differs from source
  (deployment-pending)

It classifies every entry mechanically and emits a table:

    <target> | <kind: unmanaged|edited|suspicious|versioned> | <projected source path> | <add flags>

Candidate scope:
- dotfiles directly in `$HOME` (entries starting with `.`)
- `~/.config/<app>/...` entries

Noise filtering is delegated to `$HOME/.ignore`, interpreted with `fd`: the
scan derives the top-level segments `.ignore` hides and drops matching
candidates, so the denylist never drifts (`fd -H` minus `fd -H --no-ignore`).
A small residual denylist then catches junk `.ignore` doesn't express: shell
sessions and history (`*_history`, `.bash_sessions`, `.zsh_sessions`,
`.viminfo`, `.zshrc.pre-oh-my-zsh`), tool data (`.docker`, `.copilot`,
`.colima`, `.matplotlib`, `.oh-my-zsh`, `.local`), stray `.config` dirs
(`.config/chezmoi`, `.config/test`), and non-config home entries (Desktop,
Documents, Downloads, OneDrive, workspace).

Already-versioned: directories containing `.git` (e.g. `.config/nvim`) — skip
with a note; they are managed by their own repo.

Suspicious (flag, never add silently): `.ssh`, `.gitlab`, `.env`, `.env.*`,
`.netrc`, `.pypirc`, `.npmrc`, `id_*`, `*.pem`, `*.p12`, `*.pfx`, `*.key`,
filenames matching `secret|token|credential|password`, or content matching
`BEGIN [A-Z]*PRIVATE KEY`, `ghp_`, `ghs_`, `glpat-`, `sk-`, `AKIA`, `AIza`.
Never print secret values; report filenames and reasons only.

## Workflow: add -> commit

The chezmoi workflow is two steps. `add` captures and stages a user-selected
batch; the generic commit skill creates the commit after confirmation. There is no
chezmoi-specific audit/stage/commit pipeline.

### Add
`/chezmoi/add` does discovery, selection, and capture:
- inject the scan table via the scan script
- present unmanaged and edited (deployment-pending) candidates
- user multi-selects the batch; `chezmoi add <target>` with flags
- stage the exact source paths that were added, using the path-scoped form:

    git add -- <path1> <path2> ...

Never `git add -A`, `git add .`, or `git add -u`. For deletions use
`git add -A -- <path>`. Leave pre-existing staged changes and unrelated files
untouched.

### Commit
Use the generic commit skill from a tool-capable agent on the staged batch in
the chezmoi source repo. Alternatively, run `/commit` from that repo for its
staged-only commit / edit / cancel workflow. One
commit per batch; never push. If a batch is heterogeneous and must be split,
the commit skill can be re-run per subset.

### Status
`/chezmoi/status` is read-only: scan table plus `git status` in the source
repo, for deciding batches before adding.

## Hard constraints

- NEVER `git push` or any push variant (permission-enforced; reinforced here).
- Never print secret values; report filenames and reasons only.
- Never use `git add -A`, `git add .`, or `git add -u`.
- Never unstage or reorder the user's existing staged changes.
- No destructive git commands (reset, restore, `checkout --`, clean) without explicit approval.
