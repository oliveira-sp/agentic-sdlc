# Global rules

## Context Canary

- Begin every user-facing response with `[ATTENTION INTACT]` followed by a
  space, even short confirmations and messages after session compaction.
- Never prefix machine-consumed output: commit messages, titles, generated code,
  file contents, patches, or tool arguments.
- A tool-only turn with no text needs no prefix.

## Code comments

- Write code that explains itself: names and structure over comments.
- Add a comment only when it captures a non-obvious *why* — a constraint,
  a tradeoff, a workaround, a link to an issue — that the code cannot express.
- Never narrate *what* the code does, restate the code in prose, or leave
  commented-out code behind.
- A project's own instructions (`AGENTS.md`, `CONTEXT.md`, house style)
  override this rule when they ask for more comments.
