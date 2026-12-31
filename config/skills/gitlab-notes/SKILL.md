---
name: gitlab-notes
description: Always use for any request to draft, rewrite, or edit a GitLab issue/work-item/MR note, comment, thread reply, inline diff comment, or review question — including one-sentence replies, chat-only drafts, and text for other tools, whether or not `glab` is mentioned. Covers status updates, decisions, asks, findings, handoffs, and review comments (e.g. "write a note on this issue", "draft a GitLab comment", "ask a question on this diff", or "reply in this review thread"). When using `glab`, also load the `glab` skill for CLI mechanics. Not for issue, epic, or MR descriptions.
compatibility: opencode
---

# Writing GitLab notes

Writing rules for notes and comments on GitLab issues, work items, and merge requests: audience, note types, voice, and examples. Loading or following this skill never authorizes posting, editing, or publishing anything on GitLab; publishing follows the calling workflow's explicit request and approval or permission gates. For CLI commands and flags, follow the `glab` skill's command-discovery and approval rules.

## Audience and context

Write for the thread participants and whoever acts next — not a committee of roles. Read the relevant description and recent notes before writing; consult linked requirements, project context, or code when needed. Match the contribution to its point and respond directly in replies.

## Five note types

Choose by goal and the action the reader needs, not by boilerplate headings.

- **Status** (reader stays informed): current state or what changed since the last note as outcomes, not activity; next step only if non-obvious; new risk only if present.
- **Decision** (record an already-agreed choice): decision first, 1–2 sentence why or tradeoff, what it changes or supersedes (link).
- **Ask** (reader must answer, decide, approve, or do — absorbs blockers, non-blocking questions, proposals seeking sign-off, review and re-review requests): specific ask never buried, impact or what waits, narrowed options or context; conditional tried/ruled-out and known `@mention` only, with no empty slots; proposals seeking agreement are `Ask` framed explicitly as a proposal.
- **Findings** (share investigation, test, or review conclusions so the reader can judge; includes MR review-summary verdicts): conclusion first, key evidence (links, `file:line`, errors, numbers — not raw logs), what remains unverified; recommendation only if warranted.
- **Handoff** (enable someone or some agent to resume cold): current state plus branch/MR links, verified vs not-yet-verified, remaining work and pitfalls, an explicit immediate next step, not just a sequence buried in remaining work.

### Type-selection tie-breaks

- `Status` vs `Handoff`: can the reader resume without verified/unverified and remaining-work details? Yes → `Status`; no → `Handoff`.
- `Decision` vs `Ask`: already agreed → `Decision`; seeking agreement → `Ask` framed explicitly as a proposal.
- `Findings` vs `Ask`: conclusion you stand behind → `Findings`; specific question or action needed from the reader → `Ask`.

## Size-scaled rendering

Default to 2–5 plain sentences or 2–4 tight bullets. Scale down for short replies and simple status; scale up only when evidence needs it. No `##` headings in normal notes. Canonical bold inline lead labels (`**Decision:**`, `**Need from you:**`, `**Verified:**`, `**Not verified:**`, `**Next:**`) are used only when bullets help, never stacked on tiny replies. Omit spine slots that would only pad or paraphrase other content. Length is earned by evidence, never by framing, intros, or recapping the whole thread.

## MR thread resolvability (intent)

An FYI note must never create a merge-blocking thread. Non-resolvable intent for `Status`, `Decision`, `Findings`, and `Handoff`; resolvable intent for genuine open `Ask`s (except courtesy pings). Exact flags belong to `glab`.

## Thread replies and inline review comments

These are lightweight; do not force them into multi-type spines.

- **Thread replies:** respond directly to the point; don't recap the thread or restate what it already settled; a few sentences are often enough; don't manufacture action items for informational replies.
- **Review notes** (summary reviews and inline comments): distinguish blocking problem, non-blocking suggestion, and genuine question; state known impact and supporting evidence (`file:line`, diff context); never hide a blocker behind a tentative question or turn an uncertain concern into a proven defect; use explicit labels if the project requires them or the distinction would otherwise be unclear.
- Out of scope: internal/member-only notes (`internal: true`). This skill does not define rules for them.

## Voice and epistemic discipline

- Keep exact technical terms and the project's domain vocabulary; explain non-obvious cross-domain terms briefly only when needed; no mechanical acronym expansion; do not dilute technical detail.
- Match the thread's language; keep identifiers, commands, log strings, and error messages untranslated in backticks.
- Ban tool/process diaries ("I ran X, then read Y, then checked Z") while allowing natural first person ("I couldn't reproduce on 1.4.2") and evidence-actions ("Reproduced locally on 1.4.2").
- Start with useful information, not an intro to what you're about to say; cut generic/corporate filler, repeated context, ceremonial conclusions, and sycophancy ("Great point, thanks for raising…"). When drafting in chat, return the note text without a preamble, wrapper label, or fenced code block, except for any prefix required by global response rules. Do not include chat-only prefixes in text sent to GitLab or other machine-consumed output. Use links and GitLab references (`#12`, `!34`) for supporting material while keeping the essential point in the text; code formatting for identifiers, commands, exact values.
- Distinguish observed facts, hypotheses, proposals, and agreed decisions; match certainty to evidence; never invent requirements, test results, commitments, owners, or deadlines. Never present planned or unverified testing as completed.
- Do NOT capitulate to the last speaker (or a reviewer's authority or confidence) without new evidence or a real argument; respond with your evidence or a concrete counter-question.
- Ask for missing information when it changes the meaning or requested action, unless the workflow explicitly requires drafting without further questions — in that case flag the unresolved gap (follow workflow-specific gap markers). Otherwise write what is known and flag uncertainty only where it matters.
- Editing existing text: smallest rewrite that solves the readability problem — preserve author's meaning, language, technical details, uncertainty, links, checklists, and project conventions; don't silently change scope, strengthen claims, turn proposals into decisions, or rewrite unrelated sections; a request for full rewrite allows broader presentation changes, not invention.

## Examples

Keep these short examples for type selection and evidence-first rendering. Read [`examples.md`](examples.md) only when fuller before/after examples would help.

**Proposal, not decision**

Before: The team is considering splitting the payment integration tests into a separate job; approval is still needed.

After: Proposal: split payment integration tests into a separate job. **Need from you:** approve the change or suggest another option.

**Findings**

Before: Gateway timeout at 30s; handler still running at 35s; `client.ts:42` sets `30000ms`; could not reproduce on v1.4.3.

After: Intermittent 502s coincide with the gateway's 30s timeout while the handler is still running at 35s. `client.ts:42` sets `30000ms`; I could not reproduce the issue on v1.4.3.

**Review reply**

Before: A module cache would leak the role-dependent permission map across requests; this pattern caused pollution in `auth_spec.rb`. Request-scoped memoization avoids sharing state between users.

After: I'd avoid a module-level cache: it could leak the role-dependent map across requests. Request-scoped memoization avoids sharing state between users.

## Self-check before handing off the text

- Main point easy to find; right type and spine (or lightweight reply/review).
- No empty slots or `##` headings; nothing padded or recapped.
- Claims supported, uncertainty preserved, no invented facts or commitments.
- FYI notes non-resolvable; genuine open asks resolvable.
- Publishing rules of the calling workflow still apply.
