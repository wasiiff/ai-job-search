#!/usr/bin/env python3
"""Local interview knowledge base and spaced-repetition practice queue.

Companion to /interview, /practice and /outcome. All state lives in the
gitignored ``documents/interview/`` folder; the generic playbooks that feed it
live in ``templates/interview/playbooks/`` and are safe to commit.

Two JSON files are the source of truth:

* ``kb/question-log.json`` - questions actually asked, with the best answer,
  outcome and tags.
* ``practice/review-queue.json`` - questions to revisit, with a confidence
  rating and a next-review date.

Markdown views are generated from them (``kb/question-log.md`` and
``practice/review-queue.md``) for browsing; don't edit the generated files.
`lessons.md`, `dsa-plan.md` and `mocks/` are hand-written notes initialized
from the tracked scaffolds in ``templates/interview/scaffolds/``.

Usage:
    python3 tools/interview_kb.py init
    python3 tools/interview_kb.py add-question --company Acme --question "..." ...
    python3 tools/interview_kb.py queue-add --topic RAG --question "..." ...
    python3 tools/interview_kb.py due --today 2026-12-01
    python3 tools/interview_kb.py queue-record --id <id> --confidence 4
    python3 tools/interview_kb.py summary
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

REPO = Path(__file__).resolve().parent.parent
INTERVALS = {1: 1, 2: 3, 3: 7, 4: 14, 5: 30}
RESULTS = {"hit", "miss", "unknown"}
QUESTION_HEADER = "Generated from question-log.json by tools/interview_kb.py - do not edit by hand.\n"
QUEUE_HEADER = "Generated from review-queue.json by tools/interview_kb.py - do not edit by hand.\n"


def paths(root: Path | str | None = None) -> dict[str, Path]:
    base = Path(root).resolve() if root else REPO
    root_dir = base / "documents" / "interview"
    return {
        "root": base,
        "dir": root_dir,
        "questions": root_dir / "kb" / "question-log.json",
        "questions_md": root_dir / "kb" / "question-log.md",
        "lessons": root_dir / "kb" / "lessons.md",
        "queue": root_dir / "practice" / "review-queue.json",
        "queue_md": root_dir / "practice" / "review-queue.md",
        "plan": root_dir / "practice" / "dsa-plan.md",
        "mocks": root_dir / "mocks" / "README.md",
        # Scaffolds are tracked framework assets: always read them from the
        # installed repo, not from a caller-supplied --root (which may be a
        # temp directory in tests or a different checkout).
        "scaffolds": REPO / "templates" / "interview" / "scaffolds",
    }


def read_json(path: Path, default: dict) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return dict(default)
    return data if isinstance(data, dict) else dict(default)


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="")


def clean(value: object, limit: int = 400) -> str:
    text = "" if value is None else str(value)
    text = "".join(ch if ch.isprintable() else " " for ch in text)
    return re.sub(r"\s+", " ", text).strip()[:limit]


def slug(text: str, limit: int = 36) -> str:
    return re.sub(r"[^a-z0-9]+", "-", clean(text).lower()).strip("-")[:limit] or "item"


def make_id(*parts: str) -> str:
    key = "|".join(clean(p).lower() for p in parts if p)
    return f"{slug(parts[0] if parts else 'item', 24)}-{hashlib.sha1(key.encode('utf-8')).hexdigest()[:8]}"


def today() -> str:
    return dt.datetime.now(dt.timezone.utc).date().isoformat()


def parse_date(value: str, fallback: str) -> str:
    try:
        return dt.date.fromisoformat(value[:10]).isoformat()
    except (ValueError, TypeError):
        return fallback


def add_days(date_str: str, days: int) -> str:
    base = parse_date(date_str, today())
    return (dt.date.fromisoformat(base) + dt.timedelta(days=days)).isoformat()


# --------------------------------------------------------------------------
# Rendered markdown views
# --------------------------------------------------------------------------

def render_questions(entries: list[dict]) -> str:
    lines = ["# Interview question log", "", QUESTION_HEADER.rstrip(),
             f"{len(entries)} recorded question(s). Logged by `/outcome` and `/practice`.", ""]
    for entry in sorted(entries, key=lambda e: e.get("date", ""), reverse=True):
        lines += [f"## {entry.get('date', '')} — {entry.get('company', '')} — {entry.get('role', '')} "
                  f"({entry.get('stage', '')})", "",
                  f"- **Q:** {entry.get('question', '')}",
                  f"  **Best answer:** {entry.get('answer', '') or '(not recorded)'}",
                  f"  **Result:** {entry.get('result', 'unknown')}  **Tags:** "
                  f"{', '.join(entry.get('tags', [])) or '-'}  **Source:** {entry.get('source', 'manual')}",
                  ""]
    return "\n".join(lines) + "\n"


def render_queue(items: list[dict], on_date: str) -> str:
    due = sorted((i for i in items if parse_date(i.get("next_review", ""), "9999-12-31") <= on_date),
                 key=lambda i: (i.get("next_review", ""), i.get("topic", "")))
    later = sorted((i for i in items if i not in due),
                   key=lambda i: (i.get("next_review", ""), i.get("topic", "")))
    lines = ["# Practice review queue", "", QUEUE_HEADER.rstrip(),
             f"View as of {on_date}. Record an answer with `queue-record --id <id> --confidence <1-5>`.", "",
             f"## Due ({len(due)})", ""]
    lines += [f"- **[{i.get('id')}]** {i.get('topic', '')}: {i.get('question', '')} "
              f"— confidence {i.get('confidence', 1)}/5, next {i.get('next_review', '')}"
              for i in due] or ["- (nothing due)"]
    lines += ["", f"## Later ({len(later)})", ""]
    lines += [f"- **[{i.get('id')}]** {i.get('topic', '')}: {i.get('question', '')} "
              f"— next {i.get('next_review', '')}" for i in later] or ["- (queue is empty)"]
    return "\n".join(lines) + "\n"


def render(p: dict, on_date: str) -> None:
    questions = read_json(p["questions"], {"version": 1, "entries": []})
    queue = read_json(p["queue"], {"version": 1, "items": []})
    p["questions_md"].parent.mkdir(parents=True, exist_ok=True)
    p["questions_md"].write_text(render_questions(questions.get("entries", [])), encoding="utf-8", newline="")
    p["queue_md"].parent.mkdir(parents=True, exist_ok=True)
    p["queue_md"].write_text(render_queue(queue.get("items", []), on_date), encoding="utf-8", newline="")


# --------------------------------------------------------------------------
# Commands
# --------------------------------------------------------------------------

def cmd_init(root: Path, on_date: str) -> int:
    p = paths(root)
    created: list[str] = []
    defaults = (
        (p["questions"], {"version": 1, "entries": []}),
        (p["queue"], {"version": 1, "items": []}),
    )
    for path, data in defaults:
        if not path.exists():
            write_json(path, data)
            created.append(path.relative_to(p["root"]).as_posix())
    for target, name in ((p["lessons"], "lessons.md"), (p["plan"], "dsa-plan.md"),
                         (p["mocks"], "mocks-README.md")):
        if not target.exists():
            scaffold = p["scaffolds"] / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(
                scaffold.read_text(encoding="utf-8") if scaffold.exists()
                else f"# {name}\n\nInitialize the interview KB first.\n",
                encoding="utf-8", newline="",
            )
            created.append(target.relative_to(p["root"]).as_posix())
    render(p, on_date)
    print("Created: " + (", ".join(created) if created else "nothing (already initialized)"))
    return 0


def cmd_add_question(root: Path, args: argparse.Namespace) -> int:
    p = paths(root)
    question = clean(args.question)
    if not question:
        print("--question must not be empty", file=sys.stderr)
        return 1
    result = args.result if args.result in RESULTS else "unknown"
    tags = [clean(t) for t in args.tags if clean(t)][:8]
    entry = {
        "id": make_id(args.company or "general", question),
        "date": parse_date(args.date, today()),
        "company": clean(args.company), "role": clean(args.role), "stage": clean(args.stage),
        "question": question, "answer": clean(args.answer), "result": result,
        "tags": tags, "source": clean(args.source) or "manual",
    }
    data = read_json(p["questions"], {"version": 1, "entries": []})
    entries = data.setdefault("entries", [])
    index = next((i for i, e in enumerate(entries) if e.get("id") == entry["id"]), None)
    if index is None:
        entries.append(entry)
    else:
        entries[index] = entry  # re-logging the same question updates it, never duplicates
    write_json(p["questions"], data)
    render(p, args.today)
    print(f"Logged {entry['id']} ({result}).")
    return 0


def cmd_queue_add(root: Path, args: argparse.Namespace) -> int:
    p = paths(root)
    question = clean(args.question)
    if not question:
        print("--question must not be empty", file=sys.stderr)
        return 1
    ident = make_id(args.topic or "general", question)
    data = read_json(p["queue"], {"version": 1, "items": []})
    items = data.setdefault("items", [])
    index = next((i for i, item in enumerate(items) if item.get("id") == ident), None)
    if index is None:
        items.append({
            "id": ident, "topic": clean(args.topic) or "General", "question": question,
            "playbook": clean(args.playbook), "tags": [clean(t) for t in args.tags if clean(t)][:8],
            "confidence": 1, "reviews": 0, "last_reviewed": "", "next_review": parse_date(args.today, today()),
        })
    else:
        # Re-queueing a due item that was previously logged keeps its history.
        items[index]["tags"] = sorted(set(items[index].get("tags", [])) | {clean(t) for t in args.tags if clean(t)})[:8]
    write_json(p["queue"], data)
    render(p, args.today)
    print(f"Queued {ident}.")
    return 0


def cmd_due(root: Path, args: argparse.Namespace) -> int:
    p = paths(root)
    queue = read_json(p["queue"], {"version": 1, "items": []})
    items = [i for i in queue.get("items", [])
             if parse_date(i.get("next_review", ""), "9999-12-31") <= args.today
             and (not args.topic or args.topic.lower() in clean(i.get("topic")).lower())]
    items.sort(key=lambda i: (i.get("next_review", ""), i.get("topic", "")))
    if args.json:
        print(json.dumps(items[:args.limit], ensure_ascii=False, indent=2))
    elif not items:
        print(f"Nothing due on {args.today}.")
    else:
        for item in items[:args.limit]:
            print(f"- [{item['id']}] {item.get('topic', '')}: {item.get('question', '')} "
                  f"(confidence {item.get('confidence', 1)}/5, due {item.get('next_review', '')})")
    return 0


def cmd_queue_record(root: Path, args: argparse.Namespace) -> int:
    p = paths(root)
    confidence = args.confidence
    if confidence not in INTERVALS:
        print("--confidence must be 1..5", file=sys.stderr)
        return 1
    data = read_json(p["queue"], {"version": 1, "items": []})
    items = data.setdefault("items", [])
    item = next((i for i in items if i.get("id") == args.id), None)
    if item is None:
        print(f"No queue item with id {args.id}", file=sys.stderr)
        return 1
    item["confidence"] = confidence
    item["reviews"] = int(item.get("reviews", 0)) + 1
    item["last_reviewed"] = args.today
    item["next_review"] = add_days(args.today, INTERVALS[confidence])
    write_json(p["queue"], data)
    render(p, args.today)
    print(f"Recorded {args.id}: confidence {confidence}/5, next review {item['next_review']}.")
    return 0


def cmd_summary(root: Path, on_date: str) -> int:
    p = paths(root)
    q = read_json(p["questions"], {"version": 1, "entries": []}).get("entries", [])
    items = read_json(p["queue"], {"version": 1, "items": []}).get("items", [])
    by_tag: dict[str, int] = {}
    for entry in q:
        for tag in entry.get("tags", []):
            by_tag[tag] = by_tag.get(tag, 0) + 1
    hits = sum(1 for e in q if e.get("result") == "hit")
    misses = sum(1 for e in q if e.get("result") == "miss")
    due = sum(1 for i in items if parse_date(i.get("next_review", ""), "9999-12-31") <= on_date)
    print(f"Questions logged: {len(q)} ({hits} hit, {misses} miss, {len(q) - hits - misses} unscored)")
    print(f"Queued items: {len(items)} ({due} due on {on_date})")
    if by_tag:
        print("Top tags: " + ", ".join(f"{t} ({n})" for t, n in
                                      sorted(by_tag.items(), key=lambda x: -x[1])[:10]))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=str(REPO), help="repository root (defaults to this clone)")
    sub = ap.add_subparsers(dest="command", required=True)
    for name in ("init", "summary", "render"):
        subcmd = sub.add_parser(name)
        subcmd.add_argument("--today", default=today())
    q = sub.add_parser("add-question")
    for flag in ("company", "role", "stage", "question", "answer", "date", "source"):
        q.add_argument(f"--{flag}", default="")
    q.add_argument("--result", default="unknown", choices=sorted(RESULTS))
    q.add_argument("--tags", nargs="*", default=[])
    q.add_argument("--today", default=today())
    qa = sub.add_parser("queue-add")
    for flag in ("topic", "question", "playbook"):
        qa.add_argument(f"--{flag}", default="")
    qa.add_argument("--tags", nargs="*", default=[])
    qa.add_argument("--today", default=today())
    d = sub.add_parser("due")
    d.add_argument("--today", default=today())
    d.add_argument("--topic", default="")
    d.add_argument("--limit", type=int, default=20)
    d.add_argument("--json", action="store_true")
    r = sub.add_parser("queue-record")
    r.add_argument("--id", required=True)
    r.add_argument("--confidence", type=int, required=True)
    r.add_argument("--today", default=today())
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    on_date = getattr(args, "today", today())
    if args.command == "init":
        return cmd_init(root, on_date)
    if args.command == "add-question":
        return cmd_add_question(root, args)
    if args.command == "queue-add":
        return cmd_queue_add(root, args)
    if args.command == "due":
        return cmd_due(root, args)
    if args.command == "queue-record":
        return cmd_queue_record(root, args)
    if args.command == "render":
        render(paths(root), on_date)
        print("Rendered KB markdown views.")
        return 0
    return cmd_summary(root, on_date)


if __name__ == "__main__":
    sys.exit(main())
