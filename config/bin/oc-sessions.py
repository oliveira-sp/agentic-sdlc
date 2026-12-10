#!/usr/bin/env python3
"""Read-only analysis of OpenCode sessions (opencode.db).

Subcommands:
  days    [--limit N]                day picker
  digest  --date DATE [--json]       compact per-day digest for LLM consumption
  show    SESSION_ID [--full]        readable view of one session

Reads only; never writes to the database.
"""
import argparse
import collections
import datetime
import json
import os
import re
import sqlite3
import sys

DB_DEFAULT = os.path.expanduser("~/.local/share/opencode/opencode.db")

SCHEMA = {
    "session_v2": {
        "id", "slug", "title", "directory", "agent", "model",
        "tokens_input", "tokens_output", "cost",
        "time_created", "time_updated", "parent_id", "fork_session_id",
    },
    "session_message": {"id", "session_id", "type", "seq", "time_created", "data"},
    "session_part": {"message_id", "session_id", "ordinal", "type", "data"},
}

SECRET_PATTERNS = [
    re.compile(r"glpat-[A-Za-z0-9_-]{6,}"),
    re.compile(r"gh[pousr]_[A-Za-z0-9]{6,}"),
    re.compile(r"sk-[A-Za-z0-9]{12,}"),
    re.compile(r"AKIA[A-Z0-9]{12,}"),
    re.compile(r"AIza[A-Za-z0-9_-]{16,}"),
    re.compile(r"(?i)\b(token|api[_-]?key|secret|password)\b\s*[:=]\s*[A-Za-z0-9_\-./+]{6,}"),
]

CORRECTION = re.compile(
    r"(?i)^(no,|no\b|nope|stop\b|wait\b|wrong|again\b|i said|that'?s not|"
    r"you (keep|missed|forgot|said|were)|didn'?t|don'?t|why did you)"
)

BOILERPLATE_PREFIXES = ("You are a subagent", "Handoff context", "This is a message-generation-only request")


def open_db(path):
    if not os.path.exists(path):
        sys.exit(f"error: database not found: {path}")
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    cur = con.cursor()
    for table, cols in SCHEMA.items():
        cur.execute(f"PRAGMA table_info({table})")
        found = {r[1] for r in cur.fetchall()}
        if not found:
            sys.exit(f"error: table '{table}' missing from {path}; opencode schema changed?")
        missing = cols - found
        if missing:
            sys.exit(f"error: table '{table}' missing columns {sorted(missing)}; opencode schema changed?")
    return con


def redact(text):
    for pat in SECRET_PATTERNS:
        text = pat.sub("[REDACTED]", text)
    return text


def clip(text, n):
    text = re.sub(r"\s+", " ", text or "").strip()
    return text[:n] + ("…" if len(text) > n else "")


def model_id(raw):
    if not raw:
        return "?"
    try:
        return json.loads(raw).get("id", "?")
    except (ValueError, AttributeError):
        return raw


def parse(data):
    try:
        return json.loads(data)
    except (ValueError, TypeError):
        return {}


def ts_date(ms):
    return datetime.datetime.fromtimestamp(ms / 1000).date().isoformat()


class Store:
    def __init__(self, db_path):
        self.con = open_db(db_path)
        self.cur = self.con.cursor()

    def all_sessions(self):
        self.cur.execute(
            "SELECT id, slug, title, directory, agent, model, tokens_input, tokens_output,"
            " cost, time_created, time_updated, parent_id, fork_session_id FROM session_v2"
        )
        return self.cur.fetchall()

    def sessions_on_day(self, day):
        self.cur.execute(
            "SELECT id, slug, title, directory, agent, model, tokens_input, tokens_output,"
            " cost, time_created, time_updated, parent_id, fork_session_id FROM session_v2 s"
            " WHERE date(s.time_created/1000,'unixepoch','localtime') = ?"
            "    OR EXISTS (SELECT 1 FROM session_message m WHERE m.session_id = s.id"
            "               AND m.time_created >= s.time_created"
            "               AND date(m.time_created/1000,'unixepoch','localtime') = ?)"
            " ORDER BY s.time_created",
            (day, day),
        )
        return self.cur.fetchall()

    def messages(self, sid, mtype):
        self.cur.execute(
            "SELECT data FROM session_message WHERE session_id=? AND type=? ORDER BY seq",
            (sid, mtype),
        )
        return [parse(d) for (d,) in self.cur.fetchall()]

    def parts(self, sid, mtype, ptype):
        self.cur.execute(
            "SELECT p.data FROM session_part p JOIN session_message m ON m.id = p.message_id"
            " WHERE p.session_id=? AND m.type=? AND p.type=?"
            " ORDER BY m.seq, p.ordinal",
            (sid, mtype, ptype),
        )
        return [parse(d) for (d,) in self.cur.fetchall()]

    def activity_span(self, sid, fallback, day=None):
        if day:
            self.cur.execute(
                "SELECT MIN(time_created), MAX(time_created) FROM session_message"
                " WHERE session_id=? AND time_created >= (SELECT time_created FROM session_v2 WHERE id=?)"
                "   AND date(time_created/1000,'unixepoch','localtime')=?",
                (sid, sid, day),
            )
        else:
            self.cur.execute(
                "SELECT MIN(time_created), MAX(time_created) FROM session_message WHERE session_id=?",
                (sid,),
            )
        lo, hi = self.cur.fetchone()
        if lo is None:
            return fallback
        return max(hi - lo, 0)


def exclude_closure(store, ids):
    """Given session ids, also exclude all their descendants."""
    children = collections.defaultdict(list)
    for row in store.all_sessions():
        if row[11]:
            children[row[11]].append(row[0])
    excluded, queue = set(ids), list(ids)
    while queue:
        sid = queue.pop()
        for child in children.get(sid, []):
            if child not in excluded:
                excluded.add(child)
                queue.append(child)
    return excluded


def tool_stats(parts):
    counts = collections.Counter(p.get("name", "?") for p in parts)
    failed, declined = [], []
    for p in parts:
        st = p.get("state") or {}
        if st.get("status") != "error":
            continue
        err = st.get("error") or (st.get("metadata") or {}).get("error") or {}
        if isinstance(err, dict) and err.get("type") in ("aborted", "cancelled"):
            declined.append((p, err))
        else:
            failed.append((p, err))
    return counts, failed, declined


DIGEST_BUDGETS = dict(prompts=4, prompt_chars=150, ai_chars=200, tools=8, fails=3, corrections=2)
FULL_BUDGETS = dict(prompts=10**9, prompt_chars=10**9, ai_chars=10**9, tools=10**9, fails=10**9, corrections=10**9)


def session_block(sid, row, children, store, budgets, day=None):
    _, slug, title, directory, agent, model, ti, to, cost, t0, t1, _, fork = row
    span_min = store.activity_span(sid, t1 - t0, day) / 60000
    flags = []
    if fork:
        flags.append("forked")

    user_msgs = [m.get("text", "") for m in store.messages(sid, "user")]
    real = [m for m in user_msgs if m and not m.startswith(BOILERPLATE_PREFIXES)]
    corrections = [m for m in real if CORRECTION.match(m.strip())]

    texts = store.parts(sid, "assistant", "text")
    tools = store.parts(sid, "assistant", "tool")
    counts, failed, declined = tool_stats(tools)
    if not texts:
        flags.append("abandoned")
    if failed:
        flags.append("errored")
    if declined:
        flags.append("declined")

    lines = [
        f"## {title or slug}",
        f"- `{slug}` {agent or '?'}/{model_id(model)} | {directory} | {span_min:.0f}min"
        f" | in={ti:,} out={to:,} | ${cost:.2f}"
        + (f" | {','.join(flags)}" if flags else ""),
    ]
    for m in real[: budgets["prompts"]]:
        lines.append(f"- USER: {clip(redact(m), budgets['prompt_chars'])}")
    if len(real) > budgets["prompts"]:
        lines.append(f"- …+{len(real) - budgets['prompts']} more prompts")
    for m in corrections[: budgets["corrections"]]:
        lines.append(f"- CORRECTION: {clip(redact(m), budgets['prompt_chars'])}")
    if texts:
        lines.append(f"- AI LAST: {clip(redact(texts[-1].get('text', '')), budgets['ai_chars'])}")
    else:
        lines.append("- AI LAST: (none — abandoned?)")
    if counts:
        lines.append(
            f"- TOOLS: {', '.join(f'{k}×{v}' for k, v in counts.most_common(budgets['tools']))}"
            f" | failed={len(failed)} declined={len(declined)} total={len(tools)}"
        )
    for p, err in failed[: budgets["fails"]]:
        cmd = (p.get("state") or {}).get("input") or {}
        cmd = cmd.get("command") or json.dumps(cmd)[:80]
        lines.append(f"  - FAIL [{p.get('name')}]: {clip(str(cmd), 110)} → {clip(str(err), 110)}")
    for p, err in declined[: budgets["fails"]]:
        cmd = (p.get("state") or {}).get("input") or {}
        cmd = cmd.get("command") or json.dumps(cmd)[:80]
        lines.append(f"  - DECLINED [{p.get('name')}]: {clip(str(cmd), 110)}")
    for c in children.get(sid, []):
        lines.append(f"  - child: {c[3] or '?'} | {c[1]} | {c[4] or '?'}/{model_id(c[5])} | in={c[6]:,} out={c[7]:,}")
    is_noise = not tools and to < 200
    return lines, is_noise


def cmd_days(store, args):
    rows = store.all_sessions()
    by_day = collections.defaultdict(list)
    for r in rows:
        by_day[ts_date(r[9])].append(r)
    print(f"{'date':<11} {'top':>4} {'all':>4}  {'tokens in/out':>18}  {'cost':>7}  agents / top projects")
    for day in sorted(by_day, reverse=True)[: args.limit]:
        day_rows = by_day[day]
        top = [r for r in day_rows if not r[11]]
        agents = collections.Counter(r[4] or "?" for r in top)
        dirs = collections.Counter(os.path.basename(r[3]) or r[3] for r in top)
        ti = sum(r[6] for r in day_rows)
        to = sum(r[7] for r in day_rows)
        cost = sum(r[8] for r in day_rows)
        print(
            f"{day:<11} {len(top):>4} {len(day_rows):>4}  {ti:>10,}/{to:<7,}  ${cost:>6.2f}  "
            f"{dict(agents)} | {', '.join(f'{d}×{n}' for d, n in dirs.most_common(3))}"
        )


def cmd_digest(store, args):
    excluded = set(args.exclude or [])
    if not args.exclude and os.environ.get("OPENCODE_SESSION_ID"):
        excluded = {os.environ["OPENCODE_SESSION_ID"]}
    excluded = exclude_closure(store, excluded)

    rows = [r for r in store.sessions_on_day(args.date) if r[0] not in excluded]
    top = [r for r in rows if not r[11]]
    children = collections.defaultdict(list)
    for r in rows:
        if r[11]:
            children[r[11]].append(r)

    budgets = FULL_BUDGETS if args.full else DIGEST_BUDGETS
    out, noise_count = [], 0
    for r in top:
        lines, is_noise = session_block(r[0], r, children, store, budgets, day=args.date)
        if is_noise:
            noise_count += 1
        else:
            out.extend(lines)
            out.append("")
    if noise_count:
        out.append(f"## Noise: {noise_count} probe/test sessions omitted")

    if args.json:
        data = {
            "date": args.date,
            "sessions": [
                {"id": r[0], "slug": r[1], "title": r[2], "directory": r[3], "agent": r[4],
                 "model": model_id(r[5]), "tokens_in": r[6], "tokens_out": r[7], "cost": r[8],
                 "children": len(children.get(r[0], []))}
                for r in top
            ],
        }
        print(json.dumps(data, indent=2))
        return

    print(f"# Session digest {args.date} — {len(top)} top-level / {len(rows)} total sessions\n")
    print("\n".join(out))

    ti = sum(r[6] for r in top)
    to = sum(r[7] for r in top)
    agents = collections.Counter(r[4] or "?" for r in top)
    fail_cmds = collections.Counter()
    for r in top:
        for p in store.parts(r[0], "assistant", "tool"):
            st = p.get("state") or {}
            if st.get("status") == "error" and p.get("name") in ("shell", "bash"):
                err = st.get("error") or {}
                if isinstance(err, dict) and err.get("type") in ("aborted", "cancelled"):
                    continue
                fail_cmds[((st.get("input") or {}).get("command") or "")[:90]] += 1
    print(f"\n## Cross-session\n- agents: {dict(agents)} | tokens in/out: {ti:,}/{to:,} | cost: ${sum(r[8] for r in top):.2f}")
    if fail_cmds:
        print("- repeated failing commands:")
        for c, n in fail_cmds.most_common(5):
            print(f"  - ×{n} `{c}`")


def cmd_show(store, args):
    store.cur.execute(
        "SELECT id, slug, title, directory, agent, model, tokens_input, tokens_output, cost,"
        " time_created, time_updated, parent_id, fork_session_id FROM session_v2 WHERE id=? OR slug=?",
        (args.session, args.session),
    )
    row = store.cur.fetchone()
    if not row:
        sys.exit(f"error: no session with id or slug '{args.session}'")
    budgets = FULL_BUDGETS if args.full else dict(DIGEST_BUDGETS, prompt_chars=500, ai_chars=400, fails=10)
    store.cur.execute(
        "SELECT id, slug, title, directory, agent, model, tokens_input, tokens_output, cost,"
        " time_created, time_updated, parent_id, fork_session_id FROM session_v2 WHERE parent_id=?",
        (row[0],),
    )
    children = {row[0]: store.cur.fetchall()}
    lines, _ = session_block(row[0], row, children, store, budgets)
    print("\n".join(lines))
    if not args.full:
        print("\n(use --full to lift truncation budgets)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.environ.get("OPENCODE_DB", DB_DEFAULT))
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("days", help="list days with session activity")
    p.add_argument("--limit", type=int, default=14)
    p.set_defaults(fn=cmd_days)

    p = sub.add_parser("digest", help="compact digest of one day")
    p.add_argument("--date", default=datetime.date.today().isoformat())
    p.add_argument("--exclude", action="append", help="session id to exclude (default: $OPENCODE_SESSION_ID)")
    p.add_argument("--json", action="store_true")
    p.add_argument("--full", action="store_true", help="lift truncation budgets")
    p.set_defaults(fn=cmd_digest)

    p = sub.add_parser("show", help="readable view of one session")
    p.add_argument("session", help="session id or slug")
    p.add_argument("--full", action="store_true")
    p.set_defaults(fn=cmd_show)

    args = ap.parse_args()
    if args.cmd == "digest":
        try:
            datetime.date.fromisoformat(args.date)
        except ValueError:
            sys.exit(f"error: --date must be a valid YYYY-MM-DD date, got '{args.date}'")
    store = Store(args.db)
    args.fn(store, args)


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        sys.stdout = open(os.devnull, "w")
        sys.exit(0)
