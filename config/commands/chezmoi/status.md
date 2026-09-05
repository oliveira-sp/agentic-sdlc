---
description: Read-only overview of chezmoi state: unmanaged configs, edited-in-place files, and source repo git status
---

You are executing `/chezmoi/status`.

Load and follow the **chezmoi** skill completely. Read-only: never add, stage,
commit, push, apply, or modify anything.

## Scan

Run the read-only scan to get the current state:

!`bash ~/.config/opencode/skills/chezmoi/scripts/chezmoi-scan.sh`

Also inspect the source repo git state (read-only):

SRC:
!`bash chezmoi source-path; git -C "$SRC" status --short; git -C "$SRC" log --oneline -5`

## Present

Render the scan rows grouped by kind, with a one-line summary first:

**Summary:** N edited · N unmanaged · N suspicious · N versioned · N git-pending

Then, per group (omit empty groups):

- **edited** (deployment-pending) — your `$HOME` copy differs from source;
  ready to capture with `/chezmoi/add`. Show target → source path, so the user
  sees both sides.
- **unmanaged** — not yet in source. Attach the proposed flags (`--recursive`
  for dirs, `--encrypt` when flagged) so the choice is explicit.
- **suspicious** — flagged names + reasons only, never contents. These are
  excluded from silent capture and need `--encrypt` + confirmation.
- **versioned** — directories with their own git repo; skip.
- **git-pending** — uncommitted source-repo changes (staged/unstaged split).

Present targets that appear in **both** git-pending and edited/unmanaged with a
note: committing source changes does NOT deploy; capture the file separately.

Then offer to open `/chezmoi/add` to capture a batch.

## Noise note

The scan already filters `$HOME` noise via `.ignore` (interpreted with `fd`)
plus a small residual denylist for junk `.ignore` doesn't express. Do not
re-list or re-suggest anything the scan already dropped.

## Constraints

- No writes, no `chezmoi add`, no staging, no commits, no push.
- Never print secret values; report filenames and reasons only.