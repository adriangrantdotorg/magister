#!/usr/bin/env python3
"""The counting half of the tool. Claude reads the logs and finds the lessons; this script
does everything that must be exact: which logs are new, hours, lines, days, dollars, proof
that every quote is really in its log, the lessons page, and sharing a lesson.

Python 3.9+, no installs. The product's name is read from product.json, nowhere else.

    lessons.py find                      list folders of Claude Code logs on this computer
    lessons.py sample                    set up with the example data that ships with the plugin
    lessons.py company --name N --logs P [P ...] [--instructions FILE]
    lessons.py scan                      find new logs, count them, write what Claude should read
    lessons.py report --findings FILE    check Claude's findings, do the math, write the page
    lessons.py share --lesson N|all [--to NAME ...]     add a lesson (or every lesson) to the instructions file
                                                        of each company it is for
    lessons.py unshare --lesson N|all [--to NAME ...]   take it out again
    lessons.py status
    lessons.py --test
"""
import argparse
import html
import os
import json
import re
import shutil
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from page import sent_label  # noqa: E402  (one wording for a sent lesson, 11-28-26)

PLUGIN = Path(__file__).resolve().parents[1]
PRODUCT = json.loads((PLUGIN / "product.json").read_text())
NAME, SLUG = PRODUCT["name"], PRODUCT["slug"]

IDLE_CAP = timedelta(minutes=5)      # a gap longer than this counts as 5 minutes of work
DIGEST_CHARS = 110_000               # one digest file stays small enough to read in one go
LOG_TYPES = (".jsonl", ".md", ".txt", ".log")


def fail(msg):
    print(f"❌ {msg}")
    sys.exit(1)


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def load(path, default):
    return json.loads(path.read_text()) if path.exists() else default


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def squash(text):
    return re.sub(r"\s+", " ", text).strip().lower()


def mdy(iso):
    return datetime.fromisoformat(iso).strftime("%m-%d-%y") if iso else "?"


# ---------------------------------------------------------------- reading one log

def parse_log(path):
    """Returns what one log holds: when, how long, how many lines were written, and its words."""
    if path.suffix == ".jsonl":
        got = parse_session(path)
        if got:
            return got
    text = path.read_text(errors="replace")
    day = datetime.fromtimestamp(path.stat().st_mtime).isoformat(timespec="seconds")
    first = next((ln.strip("# ").strip() for ln in text.splitlines() if ln.strip()), path.stem)
    return {"start": day, "end": day, "hours": None, "lines": 0, "title": first[:200],
            "asks": [], "result": text[-900:], "files": [], "text": text}


def parse_session(path):
    """A Claude Code session file: one JSON object per line."""
    stamps, asks, says, files, lines = [], [], [], [], 0
    for raw in path.read_text(errors="replace").splitlines():
        try:
            row = json.loads(raw)
        except ValueError:
            continue
        msg = row.get("message") if isinstance(row, dict) else None
        if not isinstance(msg, dict) or row.get("type") not in ("user", "assistant"):
            continue
        if row.get("timestamp"):
            try:
                stamps.append(datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00")))
            except ValueError:
                pass
        content = msg.get("content")
        parts = [{"type": "text", "text": content}] if isinstance(content, str) else (content or [])
        for part in parts:
            if not isinstance(part, dict):
                continue
            if part.get("type") == "text" and part.get("text", "").strip():
                text = part["text"].strip()
                if row["type"] == "assistant":
                    says.append(text)
                elif not text.startswith("<"):          # skip wrappers the app adds, keep what a person asked
                    asks.append(text)
            elif part.get("type") == "tool_use":
                inp = part.get("input") or {}
                name = part.get("name")
                if name == "Write":
                    lines += len(str(inp.get("content", "")).splitlines())
                elif name == "Edit":
                    lines += len(str(inp.get("new_string", "")).splitlines())
                elif name == "MultiEdit":
                    lines += sum(len(str(e.get("new_string", "")).splitlines()) for e in inp.get("edits", []))
                if name in ("Write", "Edit", "MultiEdit") and inp.get("file_path"):
                    f = Path(inp["file_path"]).name
                    if f not in files:
                        files.append(f)
    if not stamps or not (asks or says):
        return None
    stamps.sort()
    worked = sum((min(b - a, IDLE_CAP) for a, b in zip(stamps, stamps[1:])), timedelta())
    return {"start": stamps[0].isoformat(timespec="seconds"), "end": stamps[-1].isoformat(timespec="seconds"),
            "hours": round(worked.total_seconds() / 3600, 4), "lines": lines,
            "title": (asks[0] if asks else says[0])[:200], "asks": asks, "result": says[-1] if says else "",
            "files": files, "text": "\n".join(asks + says)}


# ---------------------------------------------------------------- where things live

class Home:
    def __init__(self, path):
        path = path or os.environ.get("LESSONS_HOME")      # a test or a second setup can point elsewhere
        self.dir = Path(path).expanduser() if path else Path.home() / f".{SLUG}"
        self.config = self.dir / "config.json"
        self.state = self.dir / "state.json"
        self.inventory = self.dir / "inventory.json"
        self.lessons = self.dir / "lessons.json"
        self.page = self.dir / "lessons.html"
        self.ledger = self.dir / "lessons.md"

    def companies(self):
        cfg = load(self.config, None)
        if not cfg or not cfg.get("companies"):
            fail(f"No companies set up yet. Run `{Path(__file__).name} sample` for the example data, "
                 f"or `company --name ... --logs ...` for your own.")
        return cfg

    def who(self, name):
        """'Live it Up (superfood powders sold by subscription, letsliveitup.com)': a company named so anyone can follow."""
        c = next((c for c in (load(self.config, {}) or {}).get("companies", []) if c["name"] == name), {})
        return describe(c) if c else name

    def log_files(self, company):
        seen = []
        for folder in company["logs"]:
            p = Path(folder).expanduser()
            if p.is_file():
                seen.append(p)
            elif p.is_dir():
                seen += sorted(f for f in p.rglob("*") if f.is_file() and f.suffix in LOG_TYPES)
        return seen


def site(url):
    return re.sub(r"^https?://(www\.)?", "", url or "").rstrip("/")


def describe(c):
    """A company's name, then what it is and its website, so someone who has never heard of it can follow."""
    bits = [b for b in (c.get("about"), site(c.get("url"))) if b]
    return f"{c['name']} ({', '.join(bits)})" if bits else c["name"]


def log_id(company, path, taken):
    base = f"{company['slug']}/{path.stem}"
    name, n = base, 2
    while name in taken and taken[name] != str(path):
        name, n = f"{base}-{n}", n + 1
    return name


# ---------------------------------------------------------------- commands: setting up

def cmd_find(home, args):
    root = Path(args.claude_dir).expanduser()
    groups = {}
    for folder in sorted(p for p in root.iterdir() if p.is_dir()) if root.is_dir() else []:
        sessions = sorted(folder.glob("*.jsonl"))
        if not sessions:
            continue
        cwd = None
        for raw in sessions[-1].read_text(errors="replace").splitlines()[:40]:
            try:
                cwd = json.loads(raw).get("cwd")
            except ValueError:
                cwd = None
            if cwd:
                break
        if not cwd:
            continue
        project = cwd.split("/.claude/worktrees/")[0]
        g = groups.setdefault(project, {"project": project, "logs": [], "sessions": 0, "last": 0})
        g["logs"].append(str(folder))
        g["sessions"] += len(sessions)
        g["last"] = max(g["last"], max(s.stat().st_mtime for s in sessions))
    rows = sorted(groups.values(), key=lambda g: -g["sessions"])
    for g in rows:
        g["last"] = datetime.fromtimestamp(g["last"]).strftime("%m-%d-%y")
        g["instructions"] = next((str(Path(g["project"]) / f) for f in ("CLAUDE.md", "AGENTS.md")
                                  if (Path(g["project"]) / f).is_file()), None)
    if args.json:
        print(json.dumps(rows, indent=2))
        return
    if not rows:
        print(f"No Claude Code logs found in {root}.")
        return
    print(f"{len(rows)} projects with Claude Code logs in {root} (most sessions first):\n")
    for i, g in enumerate(rows[: args.top], 1):
        print(f"{i:>3}. {g['project']}\n     {g['sessions']} sessions · last {g['last']} · "
              f"instructions file: {g['instructions'] or 'none found'}")
    if len(rows) > args.top:
        print(f"\n…and {len(rows) - args.top} more. Add --top {len(rows)} to see all, or --json for everything.")


def cmd_sample(home, args):
    src = PLUGIN / "samples"
    dest = home.dir / "sample"
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(src, dest)
    companies = []
    for c in json.loads((src / "companies.json").read_text()):
        companies.append({"name": c["name"], "slug": slugify(c["name"]), "about": c.get("about"), "url": c.get("url"),
                          "logs": [str(dest / c["folder"] / "logs")],
                          "instructions": str(dest / c["folder"] / "CLAUDE.md")})
    for f in (home.state, home.inventory, home.lessons, home.page, home.ledger):
        f.unlink(missing_ok=True)
    save(home.config, {"sample": True, "companies": companies})
    print(f"✅ Example data is set up: two example companies.")
    for c in companies:
        print(f"   • {describe(c)}")
    print("   The two brands are real; every log, test and number in the example is made up.")
    print(f"   A copy of the example logs is in {dest} (sharing a lesson changes that copy, never the plugin).")


def cmd_company(home, args):
    cfg = load(home.config, {"sample": False, "companies": []})
    if cfg.get("sample"):
        cfg = {"sample": False, "companies": []}
        for f in (home.state, home.inventory, home.lessons, home.page, home.ledger):
            f.unlink(missing_ok=True)
    logs = [str(Path(p).expanduser().resolve()) for p in args.logs]
    for p in logs:
        if not Path(p).exists():
            fail(f"Log folder not found: {p}")
    inst = None
    if args.instructions:
        inst = Path(args.instructions).expanduser().resolve()
        if not inst.exists():
            inst.parent.mkdir(parents=True, exist_ok=True)
            inst.write_text(f"# {args.name}: instructions for agents\n")
        inst = str(inst)
    old = next((c for c in cfg["companies"] if c["slug"] == slugify(args.name)), {})
    entry = {"name": args.name, "slug": slugify(args.name), "about": args.about or old.get("about"),
             "url": args.url or old.get("url"), "logs": logs, "instructions": inst}
    cfg["companies"] = [c for c in cfg["companies"] if c["slug"] != entry["slug"]] + [entry]
    save(home.config, cfg)
    n = len(home.log_files(entry))
    print(f"✅ {describe(entry)}: {n} logs in {len(logs)} folder(s) · instructions file: {inst or 'none (lessons can be found, not shared)'}")
    if len(cfg["companies"]) < 2:
        print("   Add at least one more company: lessons travel between companies.")


# ---------------------------------------------------------------- command: scan

def digest_entry(lid, log):
    hours = "time unknown" if log["hours"] is None else f"{round(log['hours'] * 60)} min"
    out = [f"### [{lid}] {mdy(log['start'])} · {hours} · {log['lines']} lines written"]
    asks = log.get("asks") or []
    if asks:
        out.append(f"Ask: {asks[0][:400]}")
        for more in asks[1:6]:
            out.append(f"Then asked: {more[:160]}")
    else:
        out.append(f"Starts: {log['title']}")
    if log.get("files"):
        out.append("Files: " + ", ".join(log["files"][:8]))
    out.append(f"Result: {log['result'][:900]}")
    return "\n".join(out) + "\n"


def cmd_scan(home, args):
    cfg = home.companies()
    state = load(home.state, {"read": {}})
    inventory = load(home.inventory, {})
    taken = {lid: row["path"] for lid, row in inventory.items()}
    run = home.dir / "runs" / datetime.now().strftime("%Y%m%d-%H%M%S")
    pending, total_new, total = {}, 0, 0
    print(f"{NAME}: looking for new logs\n")
    for company in cfg["companies"]:
        files = home.log_files(company)
        total += len(files)
        fresh = []
        for f in files:
            sig = [int(f.stat().st_mtime), f.stat().st_size]
            if not args.all and state["read"].get(str(f)) == sig:
                continue
            log = parse_log(f)
            lid = log_id(company, f, taken)
            taken[lid] = str(f)
            inventory[lid] = {"company": company["name"], "path": str(f), "start": log["start"], "end": log["end"],
                              "hours": log["hours"], "lines": log["lines"], "title": log["title"]}
            pending[str(f)] = sig
            fresh.append((lid, log))
        fresh.sort(key=lambda x: x[1]["start"])
        chunks, cur = [], ""
        for lid, log in fresh:
            entry = digest_entry(lid, log)
            if cur and len(cur) + len(entry) > DIGEST_CHARS:
                chunks.append(cur)
                cur = ""
            cur += entry + "\n"
        if cur:
            chunks.append(cur)
        paths = []
        for i, chunk in enumerate(chunks, 1):
            p = run / (f"{company['slug']}.md" if len(chunks) == 1 else f"{company['slug']}-{i}.md")
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(f"# {company['name']}: {len(fresh)} new logs (part {i} of {len(chunks)})\n\n"
                         f"Each entry starts with its log id in [brackets]. Quote a log by that id.\n\n" + chunk)
            paths.append(str(p))
        total_new += len(fresh)
        print(f"  {company['name']}: {len(files)} logs, {len(fresh)} new")
        for p in paths:
            print(f"    read: {p}")
    save(home.inventory, inventory)
    save(run / "pending.json", pending) if pending else None
    save(home.dir / "last_scan.json", {"run": str(run) if pending else None, "new": total_new, "total": total})
    print(f"\nReading {total_new} new logs ({total} in all).")
    if not total_new:
        print("Nothing new since the last run. The lessons page is unchanged.")
    else:
        print(f"Findings file to write: {run / 'findings.json'}")
        if home.lessons.exists():
            print(f"Lessons found on earlier runs (keep their keys): {home.lessons}")


# ---------------------------------------------------------------- command: report

def check_quote(inventory, texts, company, item, where, errors):
    lid, quote = item.get("log"), item.get("quote", "")
    row = inventory.get(lid)
    if not row:
        errors.append(f"{where}: no log with the id \"{lid}\"")
        return
    if company and row["company"] != company:
        errors.append(f"{where}: log {lid} belongs to {row['company']}, not {company}")
    if not quote.strip():
        errors.append(f"{where}: the quote from {lid} is empty")
        return
    if lid not in texts:
        texts[lid] = squash(parse_log(Path(row["path"]))["text"])
    if squash(quote) not in texts[lid]:
        errors.append(f"{where}: these words are not in {lid}: \"{quote[:120]}\"")


def cmd_report(home, args):
    cfg = home.companies()
    names = {c["name"] for c in cfg["companies"]}
    inventory = load(home.inventory, {})
    if not inventory:
        fail("Run `scan` first.")
    try:
        found = json.loads(Path(args.findings).read_text())
    except (OSError, ValueError) as e:
        fail(f"Could not read the findings file: {e}")
    old = load(home.lessons, {"lessons": [], "repeats": []})
    old_by_key = {l["key"]: l for l in old["lessons"]}
    errors, texts, lessons = [], {}, []

    for n, raw in enumerate(found.get("lessons", []), 1):
        where = f"lesson {n} ({raw.get('title', 'no title')})"
        for need in ("key", "title", "from", "learned", "instruction", "evidence", "to"):
            if not raw.get(need):
                errors.append(f"{where}: \"{need}\" is missing")
        if raw.get("from") not in names:
            errors.append(f"{where}: \"{raw.get('from')}\" is not one of your companies ({', '.join(sorted(names))})")
        for ev in raw.get("evidence", []):
            check_quote(inventory, texts, raw.get("from"), ev, where, errors)
        days = None
        tests = [inventory[t] for t in raw.get("test_logs", []) if t in inventory]
        for t in raw.get("test_logs", []):
            if t not in inventory:
                errors.append(f"{where}: test log \"{t}\" does not exist")
        if tests:
            a = min(datetime.fromisoformat(t["start"]) for t in tests)
            b = max(datetime.fromisoformat(t["end"]) for t in tests)
            days = (b.date() - a.date()).days
        if raw.get("to") and all(t.get("money") for t in raw["to"]):
            raw.pop("result", None)    # priced for every company: the page shows the money, so a result is never used
        result = raw.get("result")
        if result:
            if not str(result.get("value") or "").strip() or not str(result.get("what") or "").strip():
                errors.append(f"{where}: result needs a \"value\" (the number, e.g. \"-40%\") and \"what\" it measures")
            else:
                check_quote(inventory, texts, raw.get("from"), result, f"{where} result", errors)
                digits = re.sub(r"[^0-9.]", "", str(result["value"]))
                if digits and float(digits) not in quote_numbers(result.get("quote", "")):
                    errors.append(f"{where}: result.value {result['value']} is not a number in its quote")
        targets = []
        for t in raw.get("to", []):
            tw = f"{where} → {t.get('company')}"
            if t.get("company") not in names or t.get("company") == raw.get("from"):
                errors.append(f"{tw}: must be one of your other companies")
            if not t.get("gap"):
                errors.append(f"{tw}: \"gap\" (what they do today) is missing")
            for ev in t.get("evidence", []):
                check_quote(inventory, texts, t.get("company"), ev, tw, errors)
            if not t.get("evidence"):
                errors.append(f"{tw}: needs at least one quote showing what they do today")
            money = t.get("money")
            if money:
                vals = {}
                for field, owner in (("per_month", t.get("company")), ("rate_now", t.get("company")),
                                     ("rate_proven", raw.get("from")), ("value_each", t.get("company"))):
                    part = money.get(field) or {}
                    if not isinstance(part.get("value"), (int, float)):
                        errors.append(f"{tw}: money.{field}.value must be a number")
                        continue
                    vals[field] = part["value"]
                    check_quote(inventory, texts, owner, part, f"{tw} money.{field}", errors)
                if len(vals) == 4:
                    if not (0 <= vals["rate_now"] < vals["rate_proven"] <= 1):
                        errors.append(f"{tw}: rates must be between 0 and 1, and the proven rate higher than today's")
                    money["monthly"] = round(vals["per_month"] * (vals["rate_proven"] - vals["rate_now"]) * vals["value_each"])
                if not money.get("what"):
                    errors.append(f"{tw}: money.what (the thing counted each month, e.g. \"cancel attempts\") is missing")
            if not money and not result:
                errors.append(f"{tw}: no value. Give \"money\" (all four numbers) or the lesson's \"result\" (the measured "
                              f"change from the logs, e.g. \"-40%\" of \"where is my order\" tickets). A lesson with neither "
                              f"has no clear value and is not shown")
            prev = next((p for p in old_by_key.get(raw.get("key"), {}).get("to", []) if p["company"] == t.get("company")), {})
            targets.append({"company": t.get("company"), "gap": t.get("gap"), "evidence": t.get("evidence", []),
                            "money": money, "shared": prev.get("shared")})
        lessons.append({"key": raw.get("key"), "title": raw.get("title"), "from": raw.get("from"),
                        "learned": raw.get("learned"), "insight": raw.get("insight"), "result": result, "instruction": raw.get("instruction"),
                        "evidence": raw.get("evidence", []), "test_logs": raw.get("test_logs", []),
                        "days_tested": days, "to": targets})

    repeats = []
    for n, raw in enumerate(found.get("repeats", []), 1):
        where = f"work done twice {n} ({raw.get('title', 'no title')})"
        built = raw.get("built") or {}
        if len(built) < 2:
            errors.append(f"{where}: needs logs from at least two companies")
        groups = []
        for company, ids in built.items():
            if company not in names:
                errors.append(f"{where}: \"{company}\" is not one of your companies")
            rows = []
            for lid in ids:
                row = inventory.get(lid)
                if not row:
                    errors.append(f"{where}: no log with the id \"{lid}\"")
                elif row["company"] != company:
                    errors.append(f"{where}: log {lid} belongs to {row['company']}, not {company}")
                else:
                    rows.append(row)
            if rows:
                groups.append({"company": company, "logs": ids, "first": min(r["start"] for r in rows),
                               "hours": round(sum(r["hours"] or 0 for r in rows), 2),
                               "lines": sum(r["lines"] for r in rows)})
            elif not ids:
                errors.append(f"{where}: {company} has no logs listed")
        groups.sort(key=lambda g: g["first"])
        repeats.append({"key": raw.get("key") or slugify(raw.get("title", str(n))), "title": raw.get("title"),
                        "what": raw.get("what", ""), "built": groups})

    if errors:
        print(f"❌ The findings need {len(errors)} fix(es) before the page is written:\n")
        for e in errors:
            print(f"  - {e}")
        sys.exit(1)

    if load(home.config, {}).get("sample"):
        use_copy_of_record(lessons)

    # Lessons from earlier runs stay, unless this run names them again.
    if not args.replace:
        seen = {l["key"] for l in lessons}
        lessons = [l for l in old["lessons"] if l["key"] not in seen] + lessons
        seen_r = {r["key"] for r in repeats}
        repeats = [r for r in old["repeats"] if r["key"] not in seen_r] + repeats
    numbers = {l["key"]: l["id"] for l in old["lessons"]}
    nxt = max(numbers.values(), default=0) + 1
    for l in lessons:
        if l["key"] not in numbers:
            numbers[l["key"]], nxt = nxt, nxt + 1
        l["id"] = numbers[l["key"]]
    lessons.sort(key=lambda l: (-max((t["money"] or {}).get("monthly", 0) for t in l["to"]), l["id"]))

    save(home.lessons, {"lessons": lessons, "repeats": repeats, "updated": datetime.now().isoformat(timespec="seconds")})
    last = load(home.dir / "last_scan.json", {})
    if last.get("run"):
        state = load(home.state, {"read": {}})
        state["read"].update(load(Path(last["run"]) / "pending.json", {}))
        save(home.state, state)
    write_outputs(home)
    c = counters(lessons, repeats)
    print(f"✅ {len(lessons)} lesson(s), {len(repeats)} piece(s) of work done twice. Every quote was found in its log.\n")
    for l in lessons:
        for t in l["to"]:
            money = f" · about ${t['money']['monthly']:,} a month" if t.get("money") else ""
            status = sent_label(t) if t.get("shared") else "not shared yet"
            print(f"  Lesson {l['id']}, from {l['from']} to {t['company']}: {l['title']}{money} ({status})")
    for r in repeats:
        again = r["built"][1:]
        print(f"  Built twice: {r['title']}: {sum(g['hours'] for g in again):g} agent-hours, {sum(g['lines'] for g in again)} lines of code")
    print(f"\n  Totals: ${c['money']:,} a month in lessons not shared yet · {c['hours']:g} agent-hours (hours AI agents spent working) "
          f"and {c['lines']} lines of code spent building the same thing twice · {c['days']} days of testing another company can skip")
    cfg_now = home.companies()
    print("\n  The companies: " + "; ".join(describe(x) for x in cfg_now["companies"]))
    print(f"\nPage:   {home.page}\nLedger: {home.ledger}")
    if load(home.config, {}).get("sample"):
        if record_fits(lessons):
            print_reply("after-run", page=home.page)
        else:
            print("\n⚠️ This example run found different lessons or numbers than the signed-off reply, so there is no "
                  "fixed reply: write it yourself, from the lines above.")


COPY_OF_RECORD = PLUGIN / "samples" / "copy-of-record.json"
CHAT_OF_RECORD = PLUGIN / "samples" / "chat-of-record.md"
REPLY_START, REPLY_END = "<<<MAGISTER-REPLY", "MAGISTER-REPLY>>>"


def chat_of_record():
    """The chat replies that were signed off for the example data (Plugin V7 tab, 11-29-26), by section name."""
    text = re.sub(r"(?s)<!--.*?-->", "", CHAT_OF_RECORD.read_text())
    parts = re.split(r"(?m)^## (.+)\n", text)
    return {parts[i].strip(): parts[i + 1].strip() for i in range(1, len(parts) - 1, 2)}


def record_fits(lessons):
    """The signed-off reply states fixed numbers, so it is printed only when this run found the same two lessons
    with the same money. A run that differs gets no fixed reply, and Claude writes its own (never a wrong number)."""
    by_from = {l["from"]: l for l in lessons}
    a, b = by_from.get("HeySunday"), by_from.get("Live it Up")
    if not a or not b or len(lessons) != 2:
        return False
    money = [(t.get("money") or {}).get("monthly") for t in a["to"] if t["company"] == "Live it Up"]
    return money == [8100] and [t["company"] for t in b["to"]] == ["HeySunday"]


def print_reply(name, **fill):
    text = chat_of_record()[name]
    for k, v in fill.items():
        text = text.replace("{" + k + "}", str(v))
    print(f"\nSAY THIS, WORD FOR WORD: it is your whole reply, with nothing added before or after it.\n{REPLY_START}\n{text}\n{REPLY_END}")
WORDS = ("title", "learned", "insight", "instruction")


def use_copy_of_record(lessons):
    """On example data, every run shows the words that were signed off (11-28-26: a run wrote its own Learning,
    ending "They shipped it to everyone."). Matched by the company a lesson was learned from; numbers and quotes
    still come from the run."""
    rec = {r["from"]: r for r in load(COPY_OF_RECORD, {"lessons": []})["lessons"]}
    for l in lessons:
        r = rec.get(l["from"])
        if not r:
            continue
        for k in WORDS:
            l[k] = r.get(k)
        for t in l["to"]:
            t["gap"] = r["gap"].get(t["company"], t["gap"])


def quote_numbers(quote):
    """Every number a quote states, with "1 in 4" also read as 25 (a log may say "1 in 4" where the page says 25%)."""
    nums = {float(n) for n in re.findall(r"\d+(?:\.\d+)?", quote.replace(",", ""))}
    for a, b in re.findall(r"(\d+) (?:in|out of) (\d+)", quote):
        if float(b):
            nums.add(round(float(a) / float(b) * 100, 1))
    return nums


def counters(lessons, repeats):
    open_targets = [(l, t) for l in lessons for t in l["to"] if not t.get("shared")]
    return {
        "money": sum((t["money"] or {}).get("monthly", 0) for _, t in open_targets),
        "days": sum(l["days_tested"] or 0 for l in lessons if any(not t.get("shared") for t in l["to"])),
        "hours": round(sum(g["hours"] for r in repeats for g in r["built"][1:]), 2),
        "lines": sum(g["lines"] for r in repeats for g in r["built"][1:]),
    }


# ---------------------------------------------------------------- the ledger and the page

def write_outputs(home):
    data = load(home.lessons, {"lessons": [], "repeats": []})
    cfg = load(home.config, {})
    inventory = load(home.inventory, {})
    lessons, repeats = data["lessons"], data["repeats"]
    md = [f"# {NAME}: lessons ledger", "", f"Updated {datetime.now().strftime('%m-%d-%y at %-I:%M %p')}."
          + (" **Example data.**" if cfg.get("sample") else ""), "",
          "| # | Lesson | Learned by | For | Worth | Status |", "|---|---|---|---|---|---|"]
    for l in sorted(lessons, key=lambda l: l["id"]):
        for t in l["to"]:
            worth = f"${t['money']['monthly']:,} a month" if t.get("money") else "not priced"
            status = sent_label(t) if t.get("shared") else "⏳ Not shared"
            md.append(f"| {l['id']} | {l['title']} | {l['from']} | {t['company']} | {worth} | {status} |")
    if repeats:
        md += ["", "## Work done twice", "", "| What | Built first by | Built again by | Agent-hours | Lines |", "|---|---|---|---|---|"]
        for r in repeats:
            for g in r["built"][1:]:
                md.append(f"| {r['title']} | {r['built'][0]['company']} ({mdy(r['built'][0]['first'])}) | "
                          f"{g['company']} ({mdy(g['first'])}) | {g['hours']:g} | {g['lines']} |")
    home.ledger.write_text("\n".join(md) + "\n")
    from page import Page          # the picked look, A · Scroll Ledger (11-26-26)
    home.page.write_text(Page(lessons, inventory, cfg, PRODUCT).render(
        len(inventory), datetime.now().strftime("%m-%d-%y at %-I:%M %p"), share_text))


def esc(text):
    return html.escape(str(text), quote=True)




# ---------------------------------------------------------------- commands: sharing

def share_text(lesson, today=None):
    """The words a shared lesson adds to the other company's instructions file (the page shows the same words)."""
    today = today or datetime.now().strftime("%m-%d-%y")
    sources = ", ".join(sorted({e["log"] for e in lesson["evidence"]}))
    why = f"Insight: {lesson['insight'].strip()}\n\n" if lesson.get("insight") else ""
    return (f"## Lesson from {lesson['from']}: {lesson['title']}\n\n{lesson['instruction'].strip()}\n\n{why}"
            f"*Shared by {NAME} on {today}. Proof: {sources}.*")


def block_marks(lesson):
    return f"<!-- {SLUG}:lesson:{lesson['key']} start -->", f"<!-- {SLUG}:lesson:{lesson['key']} end -->"


def pick(home, args):
    data = load(home.lessons, None)
    if not data or not data["lessons"]:
        fail("No lessons yet. Run a scan and a report first.")
    by_name = {c["name"]: c for c in home.companies()["companies"]}
    if str(args.lesson).lower() == "all":
        # "send all": every lesson, each to every company it is for (a company it is not for is skipped, never an error)
        wanted = [w.lower() for w in (args.to or [])]
        picks = [(l, [t for t in l["to"] if not wanted or "all" in wanted or t["company"].lower() in wanted])
                 for l in data["lessons"] if l.get("to")]
        picks = [(l, ts) for l, ts in picks if ts]
        if not picks:
            fail(f"No lesson is for: {', '.join(args.to or [])}.")
        return data, picks, by_name
    try:
        n = int(args.lesson)
    except ValueError:
        fail(f"--lesson takes a number or all, not {args.lesson}.")
    lesson = next((l for l in data["lessons"] if l["id"] == n), None)
    if not lesson:
        fail(f"There is no lesson {n}. Lessons: {', '.join(str(l['id']) for l in data['lessons'])}.")
    wanted = [w.lower() for w in (args.to or [])]
    targets = [t for t in lesson["to"] if not wanted or "all" in wanted or t["company"].lower() in wanted]
    unknown = [w for w in wanted if w != "all" and w not in [t["company"].lower() for t in lesson["to"]]]
    if unknown or not targets:
        fail(f"Lesson {n} is for: {', '.join(t['company'] for t in lesson['to'])}. Not for: {', '.join(unknown) or 'nobody named'}.")
    return data, [(lesson, targets)], by_name


def cmd_share(home, args):
    data, picks, by_name = pick(home, args)
    today = datetime.now().strftime("%m-%d-%y")
    for lesson, targets in picks:
        share_one(lesson, targets, by_name, today)
    save(home.lessons, data)
    write_outputs(home)
    print(f"Page updated: {home.page}")
    if (str(args.lesson).lower() == "all" and not args.to and load(home.config, {}).get("sample")
            and record_fits(data["lessons"]) and all(t.get("shared") for l in data["lessons"] for t in l["to"])):
        print_reply("after-send-all", sent_at=datetime.now().strftime("%m-%d-%y at %-I:%M %p"))


def share_one(lesson, targets, by_name, today):
    start, end = block_marks(lesson)
    for t in targets:
        inst = by_name[t["company"]].get("instructions")
        if not inst:
            print(f"❌ {t['company']} has no instructions file set, so there is nowhere to put the lesson. "
                  f"Set one with: company --name \"{t['company']}\" --logs … --instructions <file>")
            continue
        path = Path(inst)
        text = path.read_text() if path.exists() else ""
        if start in text:
            print(f"✅ {t['company']} already has lesson {lesson['id']} ({path}). Nothing changed.")
            t["shared"] = t.get("shared") or today
            continue
        block = f"\n{start}\n{share_text(lesson, today)}\n{end}\n"
        path.write_text(text.rstrip("\n") + "\n" + block)
        t["shared"] = today
        print(f"✅ Lesson {lesson['id']} added to {t['company']}'s instructions file: {path}")
        print(f"   The page and the ledger now read: {sent_label(t)}")


def cmd_unshare(home, args):
    data, picks, by_name = pick(home, args)
    for lesson, targets in picks:
        unshare_one(lesson, targets, by_name)
    save(home.lessons, data)
    write_outputs(home)


def unshare_one(lesson, targets, by_name):
    start, end = block_marks(lesson)
    for t in targets:
        inst = by_name[t["company"]].get("instructions")
        path = Path(inst) if inst else None
        if path and path.exists() and start in path.read_text():
            text = path.read_text()
            a, b = text.index(start), text.index(end) + len(end)
            path.write_text(text[:a].rstrip("\n") + "\n" + text[b:].lstrip("\n"))
            print(f"✅ Lesson {lesson['id']} removed from {t['company']}'s instructions file: {path}")
        else:
            print(f"{t['company']} did not have lesson {lesson['id']}. Nothing changed.")
        t["shared"] = None


def cmd_status(home, args):
    cfg = load(home.config, None)
    if not cfg:
        print(f"{NAME} is not set up yet.")
        return
    print(f"{NAME}{' (example data)' if cfg.get('sample') else ''} · data in {home.dir}\n")
    for c in cfg["companies"]:
        print(f"  {describe(c)}: {len(home.log_files(c))} logs · instructions file: {c.get('instructions') or 'none'}")
    data = load(home.lessons, {"lessons": [], "repeats": []})
    print(f"\n  {len(data['lessons'])} lesson(s), {len(data['repeats'])} piece(s) of work done twice.")
    for l in sorted(data["lessons"], key=lambda l: l["id"]):
        for t in l["to"]:
            print(f"  Lesson {l['id']}, from {l['from']} to {t['company']}: {l['title']} "
                  f"({sent_label(t) if t.get('shared') else 'not shared yet'})")
    if home.page.exists():
        print(f"\nPage: {home.page}")


# ---------------------------------------------------------------- self-test

SAMPLE_FINDINGS = PLUGIN / "tests" / "sample-findings.json"


def self_test():
    """Runs the whole flow on the example data in a throwaway folder and checks every number."""
    ok = True

    def check(label, got, want):
        nonlocal ok
        good = got == want
        ok = ok and good
        print(f"{'✅' if good else '❌'} {label}: {got!r}" + ("" if good else f" (expected {want!r})"))

    def run(home, *argv):
        import contextlib
        import io
        buf = io.StringIO()
        code = 0
        with contextlib.redirect_stdout(buf):
            try:
                main(["--home", str(home), *argv])
            except SystemExit as e:
                code = e.code or 0
        return code, buf.getvalue()

    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp) / "home"
        run(home, "sample")
        cfgs = load(home / "config.json", {})["companies"]
        check("both example companies say what they are", all(c.get("about") and c.get("url") for c in cfgs), True)
        code, out = run(home, "status")
        check("status names each company with what it is", "Live it Up (superfood powders" in out, True)
        code, out = run(home, "scan")
        check("scan reads every example log", "Reading 120 new logs (120 in all)." in out, True)
        inv = load(home / "inventory.json", {})
        liu = [inv[f"live-it-up/2026-11-0{d}-{s}"] for d, s in ((3, "win-back-emails-plan-and-draft"), (4, "win-back-emails-third-email"), (5, "win-back-emails-wire-up"))]
        check("Live it Up's win-back emails: agent-hours", sum(r["hours"] for r in liu), 6.0)
        check("Live it Up's win-back emails: lines written", sum(r["lines"] for r in liu), 420)
        code, out = run(home, "report", "--findings", str(SAMPLE_FINDINGS))
        check("report accepts findings whose quotes are all in the logs", code, 0)
        check("report says which way a lesson travels in words", "Lesson 1, from HeySunday to Live it Up" in out, True)
        reply = out.split(REPLY_START + "\n", 1)[-1].split("\n" + REPLY_END, 1)[0] if REPLY_START in out else ""
        check("example data: report prints the signed-off reply, the page's path filled in",
              (bool(reply), str(home / "lessons.html") in reply, "{page}" in reply), (True, True, False))
        signed = PLUGIN.parent / "design" / "plugin-copy" / "V7 (signed off 11-29-26).txt"
        if signed.exists():
            def plain(t):
                t = re.sub(r"\*\*|`", "", t)
                return re.sub(r"\*(\w+)\*", r"\1", t)
            rec = chat_of_record()
            mine = [rec["question"]] + [f"“{k[8:]}”: {v}" for k, v in rec.items() if k.startswith("option: ")]
            for name in ("after-run", "after-send-all"):
                mine += [plain(l)[2:] if l.startswith("- ") else plain(l) for l in rec[name].splitlines()]
            doc = [l for l in signed.read_text().splitlines()[2:] if l.strip() and not re.match(r"^(👋🏾|🧪|📨) ", l)]
            doc = [l.replace("/var/folders/19/pb2j101d153gx1jcj3bttsbm0000gn/T/magister-test/data/lessons.html", "{page}")
                    .replace("11-29-26 at 9:15 PM", "{sent_at}") for l in doc]
            check(f"the fixed replies read exactly like the signed-off Plugin V7 tab ({len(doc)} lines)", [l for l in mine if l.strip()] == doc, True)
        vague = json.loads(SAMPLE_FINDINGS.read_text())
        vague["lessons"][1].pop("result")
        (Path(tmp) / "vague.json").write_text(json.dumps(vague))
        code, vout = run(Path(tmp) / "home2", "sample")
        run(Path(tmp) / "home2", "scan")
        code, vout = run(Path(tmp) / "home2", "report", "--findings", str(Path(tmp) / "vague.json"))
        check("report refuses a lesson with no clear value", (code, "no value" in vout), (1, True))
        extra = json.loads(SAMPLE_FINDINGS.read_text())
        extra["lessons"][0]["result"] = {"value": "25%", "what": "of customers who started to cancel were kept",
                                         "log": extra["lessons"][0]["evidence"][0]["log"],
                                         "quote": extra["lessons"][0]["evidence"][0]["quote"]}
        (Path(tmp) / "extra.json").write_text(json.dumps(extra))
        code, eout = run(Path(tmp) / "home2", "report", "--findings", str(Path(tmp) / "extra.json"))
        check("a priced lesson with an extra result is accepted", code, 0)
        check("\"1 in 4\" in a log counts as 25%", 25.0 in quote_numbers("Skip next month keeps 1 in 4 customers"), True)
        drift = json.loads(SAMPLE_FINDINGS.read_text())
        drift["lessons"][0]["learned"] = ("HeySunday tested “Skip Next Month” against “20% Off” on the cancel screen for 21 days. “Skip Next "
                                          "Month” kept 25% of customers who started to cancel; “20% Off” kept 10%. They shipped it to everyone.")
        (Path(tmp) / "drift.json").write_text(json.dumps(drift))
        run(Path(tmp) / "home2", "report", "--findings", str(Path(tmp) / "drift.json"))
        rec = load(COPY_OF_RECORD, {})["lessons"]
        page2 = (Path(tmp) / "home2" / "lessons.html").read_text()
        def words(page):    # the page's visible text, quotes made plain, so wording compares across pages
            return re.sub(r"\s+", " ", re.sub("[“”\"]", "'", html.unescape(re.sub(r"<[^>]+>", "", page))))
        def said(text, page):
            return re.sub("[“”\"]", "'", text) in words(page)
        check("example data shows the signed-off Learning, whatever the run wrote",
              (said(rec[0]["learned"], page2), "shipped it to everyone" in page2), (True, False))
        final = (PLUGIN.parent / "design" / "plugin-page-round-4" / "final.html")
        if final.exists():
            check("the signed-off words are the ones on the reviewed page", all(said(r["learned"], final.read_text()) for r in rec), True)
        check("the page says who each company is", "superfood powders" in (home / "lessons.html").read_text(), True)
        data = load(home / "lessons.json", {})
        first = data["lessons"][0]
        check("the cancel screen lesson is priced", first["to"][0]["money"]["monthly"], 8100)
        check("days HeySunday tested it", first["days_tested"], 21)
        c = counters(data["lessons"], data["repeats"])
        check("counters", (c["money"], c["hours"], c["lines"], c["days"]), (8100, 6.0, 420, 21))
        page = (home / "lessons.html").read_text()
        check("the page opens on what is waiting", "$8,100 a month is waiting in 2 learnings" in page, True)
        check("the page shows the value of lesson 1", "+$8,100" in page, True)
        check("the page has no Your numbers area and no work built twice", ("Your numbers" in page, "win-back" in page.split("<main", 1)[1].lower()), (False, False))
        check("the page shows what the agents will read, insight included", "Insight: Cancelling customers want a pause" in page, True)
        code, out = run(home, "scan")
        check("a second scan finds nothing new", "Reading 0 new logs" in out, True)

        bad = json.loads(SAMPLE_FINDINGS.read_text())
        bad["lessons"][0]["evidence"][0]["quote"] = "Skip next month keeps 1 in 2 customers"
        (Path(tmp) / "bad.json").write_text(json.dumps(bad))
        code, out = run(home, "report", "--findings", str(Path(tmp) / "bad.json"))
        check("report refuses a quote that is not in its log", (code, "these words are not in" in out), (1, True))

        inst = Path(load(home / "config.json", {})["companies"][1]["instructions"])
        before = inst.read_text()
        run(home, "share", "--lesson", "1", "--to", "all")
        check("sharing adds the lesson to Live it Up's instructions file", "Skip Next Month" in inst.read_text(), True)
        check("the shared lesson carries its insight", "Insight: Cancelling customers want a pause" in inst.read_text(), True)
        check("the ledger marks it sent, in the page's words", "✓ Sent to " in (home / "lessons.md").read_text(), True)
        c2 = counters(load(home / "lessons.json", {})["lessons"], data["repeats"])
        check("a shared lesson leaves the money counter", c2["money"], 0)
        run(home, "share", "--lesson", "1")
        check("sharing twice adds it once", inst.read_text().count("lesson:cancel-screen-skip-next-month start"), 1)
        run(home, "unshare", "--lesson", "1")
        check("unsharing puts the file back exactly", inst.read_text(), before)
        code, out = run(home, "share", "--lesson", "1", "--to", "HeySunday")
        check("a lesson cannot be sent to the company it came from", code, 1)

        hs = Path(load(home / "config.json", {})["companies"][0]["instructions"])
        hs_before, liu_before = hs.read_text(), inst.read_text()
        code, out = run(home, "share", "--lesson", "all")
        check("send all on example data prints the signed-off reply with the time it ran",
              (REPLY_START in out, "✓ Sent 2 learnings on " + datetime.now().strftime("%m-%d-%y at ") in out, "{sent_at}" in out),
              (True, True, False))
        sent = load(home / "lessons.json", {})["lessons"]
        check("send all marks every lesson sent to every company it is for",
              all(t.get("shared") for l in sent for t in l.get("to", [])), True)
        check("send all adds each lesson to the company it helps",
              ("Skip Next Month" in inst.read_text(), "Skip Next Month" in hs.read_text()), (True, False))
        check("send all changes both companies' files", (hs.read_text() != hs_before, inst.read_text() != liu_before), (True, True))
        run(home, "share", "--lesson", "all")
        check("send all twice adds each lesson once", inst.read_text().count("lesson:cancel-screen-skip-next-month start"), 1)
        run(home, "unshare", "--lesson", "all")
        check("unsend all puts both files back exactly", (hs.read_text(), inst.read_text()), (hs_before, liu_before))

        manifest = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text())
        market = json.loads((PLUGIN / ".claude-plugin" / "marketplace.json").read_text())
        check("plugin files carry the name from product.json", (manifest["name"], market["plugins"][0]["name"], (PLUGIN / "skills" / SLUG / "SKILL.md").is_file()), (SLUG, SLUG, True))

        # The plugin is for anyone: no file names the employer it was first built to show, or a home folder.
        private = re.compile(r"mecha" + r"nism|/Users/\w", re.I)
        named = sorted(str(p.relative_to(PLUGIN)) for p in PLUGIN.rglob("*")
                       if p.is_file() and "__pycache__" not in p.parts and ".git" not in p.parts and private.search(p.read_text(errors="ignore")))
        check("no plugin file names the first employer or a home folder", named, [])
    print("\n✅ all checks passed" if ok else "\n❌ some checks failed")
    return 0 if ok else 1


# ---------------------------------------------------------------- entry

def main(argv=None):
    ap = argparse.ArgumentParser(prog="lessons.py", description=f"{NAME}: the counting half.")
    ap.add_argument("--home", help=f"where {NAME} keeps its data (default ~/.{SLUG})")
    ap.add_argument("--test", action="store_true", help="run the self-test on the example data")
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("find")
    p.add_argument("--claude-dir", default="~/.claude/projects")
    p.add_argument("--top", type=int, default=15)
    p.add_argument("--json", action="store_true")
    sub.add_parser("sample")
    p = sub.add_parser("company")
    p.add_argument("--name", required=True)
    p.add_argument("--logs", nargs="+", required=True)
    p.add_argument("--instructions")
    p.add_argument("--about", help="what the company sells or does, and for whom, in a few plain words")
    p.add_argument("--url", help="the company's website")
    p = sub.add_parser("scan")
    p.add_argument("--all", action="store_true", help="read every log again, not only new ones")
    p = sub.add_parser("report")
    p.add_argument("--findings", required=True)
    p.add_argument("--replace", action="store_true", help="drop lessons from earlier runs that this run does not name")
    for name in ("share", "unshare"):
        p = sub.add_parser(name)
        p.add_argument("--lesson", required=True, help="a lesson number, or all")
        p.add_argument("--to", nargs="*")
    sub.add_parser("status")
    args = ap.parse_args(argv)
    if args.test:
        sys.exit(self_test())
    if not args.cmd:
        ap.print_help()
        sys.exit(2)
    home = Home(args.home)
    {"find": cmd_find, "sample": cmd_sample, "company": cmd_company, "scan": cmd_scan, "report": cmd_report,
     "share": cmd_share, "unshare": cmd_unshare, "status": cmd_status}[args.cmd](home, args)


if __name__ == "__main__":
    main()
