---
name: work-item
description: Deliver a GitLab work item end to end by running a fresh build subagent for the implementation. Use for a fresh item, resuming an unfinished one, or addressing review on its merge request.
compatibility: opencode
---

# Deliver a GitLab work item

You do the Git and GitLab orchestration for one work item and you do not implement: a fresh `build` subagent writes the code, tests, and commits in the current checkout.

This flow handles one work item in the current checkout. It does not create worktrees, move sessions, run several items in parallel, or loop over a backlog.

## Input

Accept an issue or merge request reference in any of these forms:

- `<iid>` (for example `4`) — the current project, inferred from the clone.
- `<group>/<project>#<iid>` (for example `soliveira-ai/agentic-sdlc#4`).
- A GitLab issue, work item, or merge request URL (for example `https://gitlab.com/soliveira-ai/agentic-sdlc/-/work_items/4`, `.../-/issues/4`, or `.../-/merge_requests/2`).

Resolve the reference into a project path and an IID and keep both. Use the resolved project on every GitLab call when the item is not in the current clone, and never pass a raw URL where an IID is expected.

With no reference: in an interactive session, ask for one with the question tool; in a non-interactive session (no question tool or no user to answer), print the usage line and stop:

```
Usage: @work-item <iid | group/project#iid | GitLab URL>
```

Never guess a work item, and never pick the most recent one.

## Fetch context (read-only)

Load and follow the `glab` skill before running any `glab` command. Fetch everything before changing anything: either read directly with `glab` or delegate the read-only fetch to the `gitlab-context` subagent. Both are read-only and must not edit anything. Keep every fetched item verbatim — the `build` subagent receives it without paraphrasing.

Fetch:

- **Project**: path with namespace, ID, default branch, web URL, and issue branch template when present.
- **Issue / work item**: title, state, labels, full description, milestone and assignees, every human comment (author, timestamp, body), and all linked items (link type, project, IID, state, title, description, URL). Resolve every `Blocked by:`, `Closes`, or `#<iid>` reference in the text that affects scope or readiness.
- **Merge request** (when one targets the item, or the user passed a merge request reference): title, state, description, source and target branches, URL, the diff against the target branch, the issues it closes, and every review thread with its notes (author, resolved state, file/line position, body).

If an item or merge request cannot be read, state exactly what failed and stop: do not start with partial context.

## Detect state and dispatch

After fetching context and before making any change, detect the state from git and GitLab, then dispatch:

1. **Review follow-up** when the user passed a merge request reference, or when an open merge request targets the issue. An issue reference with an open merge request redirects to that merge request instead of stopping. The branch is the merge request's source branch; the same merge request is updated, not replaced. Replying to review threads follows the `gitlab-notes` skill; resolving threads stays manual in the GitLab UI.
2. **Resume** when no open merge request targets the item but a branch for it already exists locally or on `origin`. The branch is that existing branch; its existing commits and diff against the base are progress to hand to `build`.
3. **Fresh delivery** when no branch exists for the item: create `<type>/<iid>-<slug>` from the fetched base.

If more than one candidate branch matches, or the local and remote branches disagree, stop and report the candidates instead of guessing.

## Branch naming

A branch convention documented by the repository (README, CONTRIBUTING, AGENTS.md, `docs/`, or the project's issue branch template) takes precedence. Otherwise use `<type>/<iid>-<slug>`:

- `<type>`: derived from the item's own labels or type, mapped to a Conventional Commit type (`feat`, `fix`, `docs`, `refactor`, `test`, `chore`); fall back to `feat` when none matches. Do not assume any particular label scheme.
- `<slug>`: lowercase the title, replace whitespace and separators with `-`, keep only `[a-z0-9-]`, collapse repeated `-`, trim leading and trailing `-`, and cap it at a short readable length (about 40 characters).

## Guards

Run every guard before making any change. If any guard fails, stop immediately and report the guard, the evidence, and what the user must resolve. Do not create a branch, edit files, or launch the subagent.

1. **Item is open.** The state must be `opened`. A closed or merged item stops the flow.
2. **Working tree is clean.** `git status --porcelain` must be empty (staged, unstaged, and untracked all count), and the clone must match the target project. Never stash, clean, reset, or commit unrelated work to make it pass.
3. **Branch state is unambiguous.** At most one candidate branch exists for the item and it matches the dispatch: none for fresh delivery; exactly one for resume or review follow-up, with local and remote in agreement when both exist.
4. **Base branch is fetched (fresh delivery only).** The base is the project's default branch unless the repository documents another integration branch; fetch it and verify it resolves. For resume and review follow-up, confirm the existing branch is based on the merge request's target branch or that base.
5. **Item is ready.** If the item is blocked (an open `is_blocked_by` linked item, or an unresolved `Blocked by: #<n>` whose item is open) or under-specified (no clear problem, requirements, or acceptance criteria; contradictions; decisions that would have to be invented), stop and report exactly what is missing or what blocks it. Never invent scope to keep going.
6. **Fresh-delivery branch is free.** The planned `<type>/<iid>-<slug>` branch does not exist in `refs/heads/<branch>` or `refs/remotes/origin/<branch>`.

After all guards pass:

- Fresh delivery: create the branch from the fetched base without touching any other branch: `git switch -c <branch> origin/<base>`.
- Resume or review follow-up: check out the existing branch (`git switch <branch>`, creating the local tracking branch from `origin/<branch>` when it only exists on `origin`). Never recreate, reset, or overwrite an existing branch.

## Delegate implementation to `build`

You do not implement, edit code, or paraphrase requirements. Launch one fresh `build` subagent with the `subagent` tool (`agent: "build"`).

Because subagent nesting depth is one, the child cannot fetch GitLab context itself. The prompt must contain everything it needs:

- **Mode and references**: fresh delivery, resume, or review follow-up; the work-item reference and URL; the merge request reference and URL when applicable.
- **Branch state**: `<branch>` and the base branch and commit. For fresh delivery, the branch was just created from `origin/<base>`. For resume, the existing commits (`git log --oneline <base>..HEAD`) and diff (`git diff <base>...HEAD`) already on the branch are progress to build on. For review follow-up, the merge request description, diff, and review threads to address. The subagent commits on this branch only and must not push, create or edit the merge request, switch branches, or touch `<base>`.
- **Full fetched context, verbatim**: project path, title, state, labels, full description, every human comment (author, timestamp, body), linked items (type, project, IID, state, title, description, URL), acceptance criteria, and the merge request threads for review follow-up. Do not summarize, reorder requirements, or drop comments.
- **Required report format** (the subagent must return all five sections):
  - `Status`: done / partial / blocked.
  - `Commits`: every commit with `<hash> <subject>`.
  - `Tests/proof`: exact commands run and their results, or why none apply.
  - `Gaps`: unmet acceptance criteria, open questions, anything not verified.
  - `MR evidence`: branch and base commit, final head commit, working-tree state, and the test/lint evidence suitable for the MR description (the host updates the MR).

Wait for the subagent's report. Relay any subagent question or confirmation request to the user unchanged and pass the user's answer back.

## Verify before publishing

After the subagent reports, verify instead of trusting the summary:

- All five report sections are present, and the subagent did not push or create or edit a merge request.
- `git branch --show-current` is `<branch>` and `git status --porcelain` is empty (no leftover edits or untracked files).
- `git log --oneline <base>..HEAD` lists the commits, `<base>` is untouched, and `git diff <base>...HEAD` contains only changes for this work item.
- Re-check each acceptance criterion from the work item against the diff; any missing or invented scope is a gap.
- Re-run the relevant test commands reported by the subagent and record exact commands and results.
- For review follow-up, confirm each review thread's requested change is addressed or listed as a gap.

If any check fails, or the report is partial/blocked or lists gaps, stop without pushing and report the failures, gaps, and the current branch state.

## Push and open or update the MR

Pushing the feature branch and creating or updating the merge request are part of this flow: do them directly once verification passes, without asking for an extra approval. Review and merge happen in the GitLab UI.

1. **Push only the feature branch, never force**: `git push -u origin <branch>`. Never push `<base>` or any other branch, and never use `--force`, `--force-with-lease`, or a `+` refspec.
2. **Follow the project/group MR template when present**: check local `.gitlab/merge_request_templates/*.md` and any project/group template discoverable through `glab`; when several exist, pick the one matching the item type or ask the user. If no template exists, use these sections: What changed, Why, Testing/proof, Known limits.
3. **Create or update the MR with `glab`**:
   - Fresh delivery, or resume when no merge request exists: create the merge request from `<branch>` into `<base>`, titled from the work item title unless the repository documents another convention.
   - Review follow-up: update the existing merge request (its description when needed); the push updates its diff. Do not create a new branch or a new merge request.
   - The description must keep a closing reference to the item — `Closes #<iid>`, or `Closes <group>/<project>#<iid>` when the item is in another project — even when a template is used, and include what changed, why, testing/proof, and known limits.
4. **Report the MR URL** (plus branch, commits, and test results) to the user.

Never merge the merge request, approve or revoke approval, or enable auto-merge; never rewrite published history. Never close, reopen, or edit the work item (title, description, labels, assignees, state). When addressing review notes on a merge request where a review was already done, you may reply to review threads or post notes: load and follow the `gitlab-notes` skill, show the text, and get explicit approval before publishing. Resolving review threads stays manual in the GitLab UI.
