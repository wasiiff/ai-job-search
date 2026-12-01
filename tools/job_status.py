#!/usr/bin/env python3
"""Application status management with an append-only transition history.

The tracker CSV stays the single source of truth for the current status; this
tool adds a dated, source-tagged history file per application under the
already-gitignored ``documents/applications/<company>_<role>/`` folder.

* Status moves are validated against a small state machine. Final states
  cannot be changed without ``--force`` (which still records the transition).
* Only the ``status`` and ``notes`` cells of a matched CSV row are touched.
  Every other field, the column order and the header are preserved byte-for-
  byte; a row whose commas/quotes cannot be parsed safely is refused, never
  rewritten.
* Appended note text contains no commas, double quotes or line breaks, so it
  can never shift a column.

Usage:
    python3 tools/job_status.py summary
    python3 tools/job_status.py history <company> [role]
    python3 tools/job_status.py set <company> --status <status> [--role R] [--note "..."]
    python3 tools/job_status.py due
    python3 tools/job_status.py init-history
    python3 tools/job_status.py export [--out file.json]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

REPO = Path(__file__).resolve().parent.parent
HEADER = ("date,company,sector,role,role_type,channel,status,contact_person,fit_rating,"
          "notes,cv_file,cover_letter_file,source,deadline").split(",")
C = {name: i for i, name in enumerate(HEADER)}
STATUSES = ("drafted", "applied", "interview", "offer", "hired", "rejected",
            "no_response", "offer_declined", "withdrawn")
LEGACY = {"no response": "no_response", "offer declined": "offer_declined"}
FINAL = {"hired", "rejected", "no_response", "offer_declined", "withdrawn"}
ALLOWED = {
    "drafted": {"applied", "withdrawn"},
    "applied": {"interview", "offer", "rejected", "no_response", "withdrawn"},
    "interview": {"interview", "offer", "rejected", "no_response", "withdrawn"},
    "offer": {"hired", "offer_declined", "withdrawn"},
}
FOLLOWUP_DAYS = 10
STALE_DAYS = 60
DEADLINE_SOON_DAYS = 7


def paths(root: Path | str | None = None) -> dict[str, Path]:
    base = Path(root).resolve() if root else REPO
    return {"root": base, "tracker": base / "job_search_tracker.csv",
            "applications": base / "documents" / "applications"}


def today() -> str:
    return dt.datetime.now(dt.timezone.utc).date().isoformat()


def norm_status(value: str) -> str:
    key = re.sub(r"\s+", " ", (value or "").strip().lower())
    return LEGACY.get(key, key)


def folder_name(company: str, role: str) -> str:
    """Same rule as documents/README.md's Subfolder naming."""
    source = f"{company}_{role}".lower().replace(" ", "_")
    name = re.sub(r"[^a-z0-9_]", "", source)
    name = re.sub(r"_+", "_", name).strip("_")
    return name or "unknown"


def clean_note(value: str) -> str:
    text = (value or "").strip().replace(",", " - ").replace('"', "'")
    return re.sub(r"\s+", " ", text)[:300]


def parse_date(value: str, fallback: str = "") -> str:
    try:
        return dt.date.fromisoformat((value or "")[:10]).isoformat()
    except (ValueError, TypeError):
        return fallback


def days_between(date_str: str, on_date: str) -> int | None:
    parsed = parse_date(date_str)
    if not parsed:
        return None
    return (dt.date.fromisoformat(on_date) - dt.date.fromisoformat(parsed)).days


# --------------------------------------------------------------------------
# Tracker CSV. Raw-line edits preserve the exact spelling of every other cell.
# --------------------------------------------------------------------------

def read_tracker(path: Path) -> tuple[list[str], list[list[str]]]:
    if not path.exists():
        return list(HEADER), []
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines:
        return list(HEADER), []
    header = lines[0].lstrip("\ufeff").split(",")
    if header != HEADER:
        raise ValueError("tracker header is not the canonical 14-column header; refusing to write")
    rows = []
    for number, line in enumerate(lines[1:], start=2):
        if not line.strip():
            continue
        cells = line.split(",")
        if len(cells) != len(HEADER):
            raise ValueError(
                f"tracker line {number} has {len(cells)} cells (expected {len(HEADER)}); "
                "a quoted comma or a malformed row would be corrupted by a rewrite")
        rows.append(cells)
    return header, rows


def write_tracker(path: Path, header: list[str], rows: list[list[str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        handle.write(",".join(header) + "\n")
        for row in rows:
            handle.write(",".join(row) + "\n")


def match_rows(rows: list[list[str]], company: str, role: str = "") -> list[int]:
    company_key = re.sub(r"[^a-z0-9]", "", company.lower())
    role_key = re.sub(r"[^a-z0-9]", "", role.lower())
    found = []
    for i, row in enumerate(rows):
        row_company = re.sub(r"[^a-z0-9]", "", row[C["company"]].lower())
        row_role = re.sub(r"[^a-z0-9]", "", row[C["role"]].lower())
        if row_company == company_key and (not role_key or role_key in row_role):
            found.append(i)
    return found


# --------------------------------------------------------------------------
# Append-only history
# --------------------------------------------------------------------------

def history_path(p: dict[str, Path], company: str, role: str) -> Path:
    return p["applications"] / folder_name(company, role) / "status_history.json"


def read_history(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    return data if isinstance(data, dict) and isinstance(data.get("entries"), list) else {
        "version": 1, "entries": []}


def append_history(path: Path, company: str, role: str, entry: dict) -> None:
    data = read_history(path)
    data.setdefault("version", 1)
    data["company"], data["role"] = company, role
    data.setdefault("entries", []).append(entry)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="")


def transition_ok(current: str, new: str, force: bool) -> tuple[bool, str]:
    current, new = norm_status(current), norm_status(new)
    if new not in STATUSES:
        return False, f"unknown status {new!r}; expected one of {' | '.join(STATUSES)}"
    if current == new:
        return True, "no status change"
    if current in FINAL and not force:
        return False, f"{current} is final; use --force only if you are reopening this application"
    if current in ALLOWED and new not in ALLOWED[current] and not force:
        return False, f"{current} -> {new} is not an allowed transition"
    return True, "ok"


# --------------------------------------------------------------------------
# Commands
# --------------------------------------------------------------------------

def cmd_summary(p: dict[str, Path], on_date: str, as_json: bool) -> int:
    try:
        _, rows = read_tracker(p["tracker"])
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    if as_json:
        out = []
        for row in rows:
            status = norm_status(row[C["status"]])
            quiet = days_between(row[C["notes"]].split("followed up ")[-1][:10], on_date) \
                if "followed up " in row[C["notes"]] else None
            applied = days_between(row[C["date"]], on_date)
            out.append({"company": row[C["company"]], "role": row[C["role"]], "status": status,
                        "days_since_applied": applied, "deadline": row[C["deadline"]],
                        "notes": row[C["notes"]]})
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0
    open_rows = [r for r in rows if norm_status(r[C["status"]]) not in FINAL]
    final_rows = [r for r in rows if norm_status(r[C["status"]]) in FINAL]
    drafted = [r for r in open_rows if norm_status(r[C["status"]]) == "drafted"]
    live = [r for r in open_rows if norm_status(r[C["status"]]) != "drafted"]
    for title, group in (("LIVE APPLICATIONS", live), ("DRAFTED, NOT SENT", drafted),
                         ("CLOSED", final_rows)):
        print(f"\n## {title} ({len(group)})")
        if not group:
            print("- (none)")
            continue
        print(f"{'Company':<28}{'Status':<16}{'Applied':<11}{'Quiet':<8}{'Next action'}")
        for row in group:
            status = norm_status(row[C["status"]])
            quiet = days_between(row[C["date"]], on_date)
            flags = []
            notes = row[C["notes"]]
            last_activity = max((parse_date(m[:10]) for m in re.findall(r"\d{4}-\d{2}-\d{2}", notes)),
                                default="")
            quiet = days_between(last_activity, on_date) if last_activity else quiet
            deadline = row[C["deadline"]]
            if deadline:
                remaining = days_between(on_date, deadline)
                if remaining is not None and remaining < 0:
                    flags.append("deadline passed")
                elif remaining is not None and remaining <= DEADLINE_SOON_DAYS:
                    flags.append("deadline soon")
            if status != "drafted":
                if quiet is not None and quiet >= FOLLOWUP_DAYS and notes.count("followed up ") < 2:
                    flags.append("follow-up due")
                if quiet is not None and quiet >= STALE_DAYS:
                    flags.append("stale sweep candidate")
            print(f"{row[C['company']][:27]:<28}{status:<16}{row[C['date']]:<11}"
                  f"{('-' if quiet is None else str(quiet)):<8}{', '.join(flags) or '-'}")
    print("\nCurrent status lives in job_search_tracker.csv; every change is also appended to")
    print("documents/applications/<company>_<role>/status_history.json. Use `status <company>` to see it.")
    return 0


def cmd_history(p: dict[str, Path], company: str, role: str) -> int:
    if not role:
        # The archive folder is <company>_<role>; a company alone must resolve
        # through the tracker, not through a folder named after the company.
        try:
            _, rows = read_tracker(p["tracker"])
            matches = match_rows(rows, company)
            if len(matches) == 1:
                role = rows[matches[0]][C["role"]]
            elif len(matches) > 1:
                print("Several roles match; pass a role: " +
                      ", ".join(rows[i][C["role"]] for i in matches))
                return 0
        except ValueError:
            pass
    path = history_path(p, company, role)
    if not path.exists():
        _, rows = read_tracker(p["tracker"])
        matches = match_rows(rows, company, role)
        print(f"No history file for {company!r}. Run `init-history` to backfill from the tracker"
              + (f" ({len(rows)} tracker row(s))." if not matches else "."))
        return 0
    data = read_history(path)
    print(f"# Status history: {data.get('company', company)} — {data.get('role', role)}\n")
    if not data["entries"]:
        print("- (no transitions recorded)")
    for entry in data["entries"]:
        arrow = f"{entry.get('from') or 'start'} -> {entry.get('to')}"
        print(f"- {entry.get('date', '')}: {arrow} "
              f"[{entry.get('source', 'manual')}]" + (f" — {entry['note']}" if entry.get("note") else ""))
    return 0


def cmd_set(p: dict[str, Path], args: argparse.Namespace) -> int:
    try:
        header, rows = read_tracker(p["tracker"])
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    matches = match_rows(rows, args.company, args.role)
    if not matches:
        print(f"No tracker row matches {args.company!r}" + (f" / {args.role!r}" if args.role else ""),
              file=sys.stderr)
        return 1
    if len(matches) > 1 and not args.role:
        print("Several rows match; pass --role to disambiguate: " +
              ", ".join(rows[i][C["role"]] for i in matches), file=sys.stderr)
        return 1
    index = matches[0]
    row = rows[index]
    old = norm_status(row[C["status"]])
    new = norm_status(args.status)
    ok, reason = transition_ok(old, new, args.force)
    if not ok:
        print(reason, file=sys.stderr)
        return 1
    note = clean_note(args.note)
    if ok and old == new and not note:
        print(f"Already {old}; nothing to do.")
        return 0
    row[C["status"]] = new
    change_date = parse_date(args.date, today())
    # A dated marker resets the quiet clock for the next /status and /outcome
    # run; an undated status change would leave the row looking stale.
    marker = clean_note(f"status {old} to {new} {change_date}" + (f"; {note}" if note else ""))
    row[C["notes"]] = (row[C["notes"]].rstrip(" ;") + f" ; {marker}").strip(" ;")[:1000]
    write_tracker(p["tracker"], header, rows)
    append_history(history_path(p, row[C["company"]], row[C["role"]]),
                   row[C["company"]], row[C["role"]],
                   {"date": parse_date(args.date, today()), "from": old, "to": new,
                    "source": clean_note(args.source) or "manual", "note": note})
    print(f"{row[C['company']]} — {row[C['role']]}: {old} -> {new} "
          f"({'note-only' if old == new else 'status changed'}).")
    return 0


def cmd_due(p: dict[str, Path], on_date: str, as_json: bool) -> int:
    try:
        _, rows = read_tracker(p["tracker"])
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    actions = []
    for row in rows:
        status = norm_status(row[C["status"]])
        if status in FINAL or status == "drafted":
            continue
        notes = row[C["notes"]]
        dates = re.findall(r"\d{4}-\d{2}-\d{2}", notes)
        last = max(dates, default=row[C["date"]][:10])
        quiet = days_between(last, on_date)
        if quiet is not None and quiet >= FOLLOWUP_DAYS and notes.count("followed up ") < 2:
            actions.append({"company": row[C["company"]], "role": row[C["role"]],
                            "action": "follow-up due", "days": quiet})
        deadline = row[C["deadline"]]
        if deadline:
            remaining = days_between(on_date, deadline)
            if remaining is not None and remaining <= DEADLINE_SOON_DAYS:
                actions.append({"company": row[C["company"]], "role": row[C["role"]],
                                "action": "deadline soon" if remaining >= 0 else "deadline passed",
                                "days": remaining})
    if as_json:
        print(json.dumps(actions, ensure_ascii=False, indent=2))
    elif actions:
        for item in actions:
            print(f"- {item['company']} — {item['role']}: {item['action']} ({item['days']} days)")
    else:
        print("No follow-ups or deadlines need attention today.")
    return 0


def cmd_init_history(p: dict[str, Path], on_date: str) -> int:
    try:
        _, rows = read_tracker(p["tracker"])
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    created = 0
    for row in rows:
        path = history_path(p, row[C["company"]], row[C["role"]])
        if path.exists():
            continue
        status = norm_status(row[C["status"]])
        append_history(path, row[C["company"]], row[C["role"]],
                       {"date": parse_date(row[C["date"]], on_date), "from": "", "to": status,
                        "source": "backfill", "note": "current status from tracker"})
        created += 1
    print(f"Backfilled {created} history file(s); existing files were left untouched.")
    return 0


def cmd_export(p: dict[str, Path], out: str) -> int:
    try:
        _, rows = read_tracker(p["tracker"])
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    payload = []
    for row in rows:
        payload.append({**{name: row[i] for i, name in enumerate(HEADER)},
                        "history": read_history(history_path(p, row[C["company"]], row[C["role"]])).get("entries", [])})
    text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    if out:
        Path(out).write_text(text, encoding="utf-8", newline="")
        print(f"Exported {len(payload)} application(s) to {out}.")
    else:
        print(text)
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=str(REPO), help="repository root (defaults to this clone)")
    sub = ap.add_subparsers(dest="command", required=True)
    summary = sub.add_parser("summary", help="table of every applied job and next action")
    summary.add_argument("--today", default=today())
    summary.add_argument("--json", action="store_true")
    hist = sub.add_parser("history", help="show the transition log for one application")
    hist.add_argument("company")
    hist.add_argument("role", nargs="?", default="")
    setp = sub.add_parser("set", help="change a status with validation and history")
    setp.add_argument("company")
    setp.add_argument("--role", default="")
    setp.add_argument("--status", required=True)
    setp.add_argument("--note", default="")
    setp.add_argument("--date", default="")
    setp.add_argument("--source", default="manual")
    setp.add_argument("--force", action="store_true")
    due = sub.add_parser("due", help="follow-ups and deadlines needing attention")
    due.add_argument("--today", default=today())
    due.add_argument("--json", action="store_true")
    init = sub.add_parser("init-history", help="backfill history from existing tracker rows")
    init.add_argument("--today", default=today())
    exp = sub.add_parser("export", help="dump rows plus history as JSON")
    exp.add_argument("--out", default="")
    args = ap.parse_args(argv)
    p = paths(args.root)
    if args.command == "summary":
        return cmd_summary(p, args.today, args.json)
    if args.command == "history":
        return cmd_history(p, args.company, args.role)
    if args.command == "set":
        return cmd_set(p, args)
    if args.command == "due":
        return cmd_due(p, args.today, args.json)
    if args.command == "init-history":
        return cmd_init_history(p, args.today)
    return cmd_export(p, args.out)


if __name__ == "__main__":
    sys.exit(main())
