---
name: review-mr
description: Review a GitLab merge request with the review method and post verified findings as GitLab draft notes for the user to edit and submit in the GitLab UI. Use when asked to review a merge request or invoked as "@review-mr <mr-ref>".
compatibility: opencode
---

# Review a merge request into GitLab draft notes

Review one GitLab merge request with the same method as the `review` skill and post the verified findings as GitLab draft notes (a pending review) on that merge request. The host session fetches the merge request read-only from GitLab, delegates the review to a fresh `reviewer` subagent, verifies the findings, and creates draft notes. The flow never publishes the review; the user edits and submits the pending review in the GitLab UI.

This flow handles one merge request in the current checkout. It does not create worktrees, move sessions, check out or switch branches, run several reviews in parallel, or loop over a list of merge requests.

## Input

Accept a merge request reference in any of these forms:

- `<iid>` (for example `12`) — the current project, inferred from the clone.
- `<group>/<project>!<iid>` (for example `soliveira-ai/agentic-sdlc!5`).
- A GitLab merge request URL (for example `https://gitlab.com/soliveira-ai/agentic-sdlc/-/merge_requests/5`).

With no reference, resolve the merge request for the current branch: use the open merge request whose source branch is the current branch. If no merge request resolves, or more than one matches, stop with the usage line:

```
Usage: @review-mr <iid | group/project!iid | GitLab URL>
```

Never guess a merge request or pick the most recent one. Resolve the reference to a project path and IID and keep both; pass `-R <group/project>` on every GitLab call when the merge request is not in the current clone, and never pass a raw URL where an IID is expected.

## Load the review method

Load and follow the `review` skill for the review method: assembling the brief, launching the `reviewer` subagent, and verifying findings. The `reviewer` agent owns the review criteria and report format; do not duplicate them here. The differences for a merge request are that the target and change set come from GitLab, the requirement/spec includes the linked or closing issue, and verified findings become draft notes instead of a conversation report.

## Fetch context (read-only)

Load and follow the `glab` skill before running any `glab` command. Fetch everything before creating anything, directly with these read-only `glab` commands. Never delegate merge request fetches to `gitlab-context`: its merge request commit lookup can read local `git log` and return the wrong commit list when the checkout is on another branch. Never use author-session context or the author's local checkout as review input, and never create, edit, publish, or delete anything while fetching.

Fetch with these commands and keep the results verbatim:

- **Merge request**: `glab mr view <iid> --output json` for title, description, state, source and target branches, URL, IID, the latest diff version's `diff_refs` (`base_sha`, `start_sha`, `head_sha`), and pipeline metadata.
- **Change set**: `glab mr diff <iid> --raw` for the full diff against the target branch and the changed files, plus commits with `glab api` GET `projects/:id/merge_requests/<iid>/commits` (substitute the merge request IID for `<iid>`; `:id` resolves to the current project ID) — a plain GET; state the endpoint and why no subcommand fits (glab has no `glab mr commits`), and never use the local checkout's `git log` for merge request commits. No code checkout is required.
- **Requirement/spec**: the linked or closing issue (from the merge request description, such as `Closes #<n>`) with `glab issue view <n> --comments`, including its title, description, acceptance criteria, and human comments. Include every linked issue; when none is linked, record `Requirement/spec: not supplied`.
- **Existing review state**: every existing review thread and note with `glab mr note list <iid> --output json` (file/line position, author, resolved state, and body), plus every existing draft note with `glab mr note draft list <iid> --output json`, so duplicates can be avoided.
- **CI status**: the latest pipeline status for the merge request head from the merge request's pipeline metadata (or its pipeline ID), never the current branch's pipeline.
- **Repo conventions**: when the current checkout contains the repository, include the existing `AGENTS.md`, `CONTEXT.md`, ADRs, and documented test/lint commands as the `review` skill does; never check out or switch branches to get them. When they are unavailable, say so in the brief.

## Guards

Run every guard before launching the reviewer or creating a draft note. If any guard fails, stop immediately and report the guard, the evidence, and what the user must resolve.

1. **Merge request is open.** The state must be `opened`. A closed or merged merge request stops the flow.
2. **Context and diff are readable.** Title, description, source and target branches, full diff, commits, linked issue when present, existing threads, draft notes, CI status, and diff refs must be readable. If a fetch fails or the diff is empty or unreadable, state exactly what failed and stop; do not review a partial merge request.
3. **Source head is identifiable.** The latest diff version's `head_sha` and position SHAs must be identifiable from the merge request diff refs or versions. If the source head cannot be identified, stop; never create inline draft notes for an unknown head.

Never require or perform a code checkout or branch switch to run the review.

## Assemble the brief and delegate

Build one self-contained brief as the `review` skill specifies, using the fetched GitLab values in place of a local checkout:

- **Target and scope**: invocation, resolved project and merge request IID/URL, source and target branches, diff refs, and the exact `glab` commands used.
- **Change set**: changed files, commits, and the complete merge request diff.
- **Requirement/spec**: the merge request description and linked issue description with acceptance criteria and comments, or `Requirement/spec: not supplied`.
- **Repo conventions**: fetched conventions when available, otherwise that they are unavailable.
- **Scope limits**: review the supplied merge request change set only; surrounding files may be unreadable when the checkout does not match the source branch, and anything unreadable must be marked unverified.

Pass the full change set and context verbatim — do not summarize, reorder, or drop content. Launch one fresh `reviewer` subagent with the `subagent` tool (`agent: "reviewer"`). Wait for its report.

## Verify findings

Verify every returned finding against the actual merge request diff and any readable files, as the `review` skill requires:

1. Confirm each cited file/line and quoted evidence against the fetched diff.
2. Confirm the finding follows from the supplied change set and that its classification and impact are accurate.
3. Drop findings not supported by the diff, and correct wrong file/line references, classification, or impact. Keep the reviewer's `What this change does` summary, `Conclusion`, `Verdict`, optional `Not checked` and `Lean` lines, and each surviving finding. Say briefly which findings were dropped or corrected and why.

## Create GitLab draft notes only

Load and follow the `gitlab-notes` skill for the note text; the summary uses its Findings type and inline comments follow its review-note rules. Only draft notes are created.

- **One summary draft note**: create with `glab mr note draft create <iid> --message <body>` for the conclusion, key evidence, what remains unverified, and the reviewed `head_sha`. Do not paste the whole report; keep what the author needs to judge.
- **Inline diff draft notes**: only for findings that map to an exact file and line position in the latest merge request diff version. Create with `glab mr note draft create <iid> --file <path> --line <line-or-range> --message <body>` for added or context lines on the new side, and `--old-line <line>` (also with `--file`) for removed lines; both target the latest merge request diff version. `--line` and `--old-line` cannot be combined. A finding that cannot be placed exactly stays in the summary or is reported as unplaced; never approximate a position.
- **Native draft commands**: use `glab mr note draft` (glab 1.141.0): list pending drafts with `glab mr note draft list <iid> --output json`, then create summary or inline drafts with `glab mr note draft create` as above. No `glab api` call is needed for drafts; never create published notes with `glab mr note create`.
- **Duplicates**: before creating any draft, list pending drafts and existing review threads with `glab mr note draft list <iid> --output json` and `glab mr note list <iid> --output json`. For an inline finding, skip creation when an existing draft or review thread matches the same file/line and point, and report it as already drafted or already discussed. For the summary, skip creation when an unpositioned draft (no file/line position) already carries the verdict for the same `head_sha`, and report it as already drafted; a different `head_sha` still gets a new summary.
- **Permissions**: the host must be allowed `glab mr note draft list*` and `glab mr note draft create*`, plus read-only merge request, issue, review-thread, and CI commands; `glab mr note draft publish*`, `glab mr note create*`, `glab mr approve*`, `glab mr revoke*`, and `glab mr merge*` stay denied. If a permission blocks a request, stop and report it; never work around it. Those rules live in machine-local `opencode.jsonc` managed by chezmoi; the `reviewer` agent's read-only permissions stay in its agent frontmatter.

## Never

Never submit or publish the pending review (including `glab mr note draft publish`), bulk-publish draft notes, create published notes (`glab mr note create`), approve or revoke approval, merge, resolve threads, push, edit code, edit the merge request or work item, or delete existing notes. The user edits and submits the pending review in the GitLab UI.

## Report

After creating draft notes, report the merge request, how many draft notes were created and where, findings skipped as duplicates or unplaced, and findings dropped or corrected with reasons. State plainly that the review is pending in the user's GitLab UI and has not been published.
