"""The learnings page the plugin writes after a run, in the look picked on 11-26-26 (A · Scroll Ledger, the live site's
design): one gold-capped scroll per learning that unfolds from the middle out, Today / The Learning / Time Saved / The
Value beside the Learned From → Applicable To strip, and a Send learning button that opens what to say to Claude.

The styles, script and top bar come from `page_assets/`, written by `Demo/design/plugin-page-round-1/build.py
--export`; this file only draws the words from a run's data. Example companies get a dotted gold underline and a
tooltip; work built twice is not shown (nobody can act on it; it stays in the ledger file)."""
import html
import json
import re
from datetime import datetime
from pathlib import Path

ASSETS = Path(__file__).resolve().parent / "page_assets"
ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV", "XV", "XVI", "XVII",
         "XVIII", "XIX", "XX"]
NEWTAB = '<span class="sr"> (opens in a new tab)</span>'
LINKEDIN = "https://www.linkedin.com/in/adriangrant3/"
SEND = ('<svg class="ic" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round"><path d="M4 12l16-7-6 16-3-7z"/></svg>')
UP = ('<svg class="ic" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" '
      'stroke-linecap="round" stroke-linejoin="round"><path d="M6 15l6-6 6 6"/></svg>')
CHEV = ('<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" '
        'stroke-linecap="round" stroke-linejoin="round"><path d="M9 6l6 6-6 6"/></svg>')
COPY = ('<svg class="ic" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round"><rect x="8" y="8" width="11" height="11" rx="2"/><path d="M5 15V6a1 1 0 0 1 1-1h9"/></svg>')


def sent_label(t):
    """The one wording for a lesson sent to a company: the page, the ledger, the script's lines and the chat reply all use it."""
    return f"✓ Sent to {t['company']} on {t['shared']}"


def esc(text, quote=True):
    return html.escape(str(text), quote=quote)


def curly(text):
    """Straight quotes as typeset ones ("Skip Next Month" → “Skip Next Month”, Live it Up's → Live it Up’s)."""
    return re.sub(r'"([^"]*)"', "“\\1”", str(text)).replace("'", "’")


def money(n):
    return f"${n:,.0f}"


def pct(x):
    return f"{x * 100:g}%"


def site(url):
    return re.sub(r"^https?://(www\.)?", "", url or "").rstrip("/")


def log_date(lid):
    m = re.search(r"/(\d{4})-(\d\d)-(\d\d)", lid)
    return f"{m.group(2)}-{m.group(3)}-{m.group(1)[2:]}" if m else ""


def and_list(xs):
    xs = list(xs)
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


class Page:
    def __init__(self, lessons, inventory, cfg, product):
        self.lessons = sorted(lessons, key=lambda l: l["id"])
        self.inv = inventory
        self.sample = bool(cfg.get("sample"))
        self.companies = cfg.get("companies", [])
        self.names = [c["name"] for c in self.companies]
        self.product = product
        self.github = f"https://github.com/adriangrantdotorg/{product['slug']}"

    # ---- company names: one mark, the same everywhere (example data only)
    def co(self, text):
        out = esc(curly(text), quote=False)
        if not self.sample:
            return out
        for n in sorted(self.names, key=len, reverse=True):
            out = out.replace(esc(n), f'<span class="co" tabindex="0" role="button" aria-expanded="false" '
                                      f'aria-controls="co-tip" data-co="{esc(n)}">{esc(n)}</span>')
        return out

    def co_data(self):
        if not self.sample:
            return ""
        data = {c["name"]: {"about": c.get("about") or "", "url": c.get("url") or "", "site": site(c.get("url"))}
                for c in self.companies}
        return (f'<script type="application/json" id="co-data">{json.dumps(data)}</script>'
                '<div id="co-tip" class="co-tip" role="tooltip" hidden></div>')

    def company_of(self, lid):
        return self.inv.get(lid, {}).get("company") or lid.split("/")[0]

    # ---- one learning
    def strip(self, l, t):
        return (f'<div class="route-x"><div class="gm"><span class="gm-glow" aria-hidden="true"><b></b><b></b></span><span class="pane">'
                f'<span class="cell"><i>Learned From</i><span class="wm">{self.co(l["from"])}</span></span>'
                f'<span class="arrow" aria-hidden="true">{CHEV}</span>'
                f'<span class="cell"><i>Applicable To</i><span class="list"><span class="li"><span class="wm">{self.co(t["company"])}</span></span></span></span>'
                f'</span></div></div>')

    def rows(self, l, t):
        """Today and The Learning, then Time Saved and The Value set apart with green labels (his pick, 11-28-26). The
        value is always a number: dollars a month, else the measured result (never "Not Priced": 11-28-26)."""
        m, r = t.get("money"), l.get("result")
        pay = []
        if l.get("days_tested"):
            pay.append(f'<dt><span>Time Saved</span></dt><dd><span class="val"><b>{l["days_tested"]} days</b>'
                       f'<span>of testing {self.co(t["company"])} can skip</span></span></dd>')
        if m:
            pay.append(f'<dt><span>The Value</span></dt><dd><span class="val"><b>+{money(m["monthly"])}</b>'
                       f'<span>a month for {self.co(t["company"])}</span></span></dd>')
        elif r:
            pay.append(f'<dt><span>The Value</span></dt><dd><span class="val"><b>{esc(r["value"])}</b>'
                       f'<span>{self.co(r["what"])}, measured at {self.co(l["from"])}</span></span></dd>')
        return (f'<dl class="elv"><dt>Today</dt><dd>{self.co(t["gap"])}</dd>'
                f'<dt>The Learning</dt><dd><p class="dp">{self.co(l["learned"])}</p></dd></dl>'
                + (f'<div class="pay p1"><dl class="elv">{"".join(pay)}</dl></div>' if pay else ""))

    def send(self, n, t):
        if t.get("shared"):
            return f'<span class="sent">{esc(sent_label(t))}</span>'
        return (f'<button type="button" class="tg tA" aria-expanded="false" aria-controls="fold-{n}"><span class="off">{SEND}'
                f'<span>Send learning to {esc(t["company"])}</span></span><span class="on">{UP}<span>Hide learning</span></span></button>')

    def proof(self, l, t):
        m = t.get("money")
        ev = l["evidence"] + t["evidence"] + ([m[k] for k in ("per_month", "rate_now", "rate_proven", "value_each")] if m else [])
        out, seen = [], set()
        for e in ev:
            if (e["log"], e["quote"]) not in seen:
                seen.add((e["log"], e["quote"]))
                out.append(e)
        return out

    def agents_read(self, l, t):
        """What the other company's agents will read, set as a page of their instructions file, never a code block
        (11-26-26: a code block "makes them think that this area is copyable when it is not")."""
        n = len({e["log"] for e in l["evidence"]})
        ins = f'<p><i>Insight: {self.co(l["insight"])}.</i></p>' if l.get("insight") else ""
        return (f'<div class="fx"><span class="fx-h">What {self.co(t["company"])}’s Agents Will Read</span>'
                f'<div class="ar-doc"><span class="ar-tab">{self.co(t["company"])} · Instructions File</span>'
                f'<h4>Learning From {self.co(l["from"])}: {esc(curly(l["title"]), quote=False)}</h4><p>{self.co(l["instruction"])}</p>{ins}'
                f'<p class="ar-foot">Added by {esc(self.product["name"])} · Proof: {n} {self.co(l["from"])} log{"s" if n != 1 else ""}</p></div></div>')

    def fold(self, n, l, t, block):
        say = f"/magister send lesson {l['id']} to {t['company']}"   # with /magister, Claude always loads the skill
        ev = self.proof(l, t) + ([l["result"]] if l.get("result") and l["result"] not in self.proof(l, t) else [])
        items = "".join(f'<li><q>{esc(e["quote"])}</q><span class="src">{self.co(self.company_of(e["log"]))} · '
                        f'{log_date(e["log"])} · {esc(e["log"])}</span></li>' for e in ev)
        if t.get("shared"):
            say_box = ""
        else:
            say_box = (f'<div class="fx"><span class="fx-h">Say This to Claude</span><div class="say"><code>{esc(say)}</code>'
                       f'<button type="button" class="cp" data-copy="{esc(say)}">{COPY}<span aria-live="polite">Copy</span></button></div></div>')
        return (f'<div class="fold" id="fold-{n}"><div class="fold-in"><div class="fx-wrap">{say_box}{self.agents_read(l, t)}'
                f'<details class="fx proofs"><summary>Where Each Number Comes From ({len(ev)} Quotes From the Logs)</summary><ul>{items}</ul></details>'
                f'</div></div></div>')

    def heading(self, l):
        """The concise insight is the heading; a lesson
        whose logs don't say why keeps its title."""
        text = (l.get("insight") or l["title"]).strip().rstrip(".")
        return esc(curly(text), quote=False)

    def learning(self, n, l, t, block):
        roll = lambda side: f'<span class="roll {side}" aria-hidden="true"><span class="cap t"></span><span class="cap b"></span></span>'
        return f'''
<article class="lrn across unfold" id="learning-{n}" aria-labelledby="h-{n}">{roll("l")}
  <div class="sheet">
    <div class="copy"><span class="num">Learning {ROMAN[n - 1] if n <= len(ROMAN) else n}</span><h2 id="h-{n}">{self.heading(l)}</h2>{self.strip(l, t)}
      <div class="tg-row">{self.send(n, t)}</div></div>
    <div class="rows">{self.rows(l, t)}</div>{self.fold(n, l, t, block)}
  </div>{roll("r")}
</article>'''

    # ---- the page
    def render(self, logs, updated, block_for):
        pairs = [(l, t) for l in self.lessons for t in l["to"]]
        waiting = sum((t.get("money") or {}).get("monthly", 0) for _, t in pairs if not t.get("shared"))
        open_n = sum(1 for _, t in pairs if not t.get("shared"))
        if not pairs:
            h1 = "No learnings yet"
        elif waiting:
            h1 = f"{money(waiting)} a month is waiting in {open_n} learning{'s' if open_n != 1 else ''}"
        elif open_n:
            h1 = f"{open_n} learning{'s' if open_n != 1 else ''} ready to send"
        else:
            h1 = "Every learning is sent"
        lead = f"two example companies, {and_list(self.names)}" if self.sample and len(self.names) == 2 else and_list(self.names) if self.names else "your companies"
        desc = self.co(f"{self.product['name']} read {logs} AI agent logs from {lead}. Below are wins one business already "
                       f"has that others are still missing. Send the learning to fill that gap."
                       if pairs else f"{self.product['name']} read {logs} AI agent logs from {lead}. Nothing one company learned is missing at another, so far.")
        body = "".join(self.learning(n, l, t, block_for(l)) for n, (l, t) in enumerate(pairs, 1))
        if self.sample:
            foot = (f'<footer class="foot"><span>*This is a demo using example data. For the real thing visit '
                    f'<a href="{self.github}" target="_blank" rel="noopener">GitHub{NEWTAB}</a>.</span>'
                    f'<span>Created by <a href="{LINKEDIN}" target="_blank" rel="noopener">A&#100;rian Grant{NEWTAB}</a> · © <span class="yr">{datetime.now().year}</span></span></footer>')
        else:
            foot = (f'<footer class="foot"><span>Read {logs} logs · Updated {esc(updated)} · Nothing left this computer.</span>'
                    f'<span>Created by <a href="{LINKEDIN}" target="_blank" rel="noopener">A&#100;rian Grant{NEWTAB}</a> · © <span class="yr">{datetime.now().year}</span></span></footer>')
        chip = '<span class="demo">Example Data</span>' if self.sample else ""
        nav = (ASSETS / "nav.html").read_text().replace("{{CHIP}}", chip)
        fonts = (ASSETS / "fonts.txt").read_text().strip()
        return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(self.product["name"])} · Learnings</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="{fonts}" rel="stylesheet">
<script>document.documentElement.classList.add('js')</script>
<style>{(ASSETS / "style.css").read_text()}</style>
</head><body>
<div class="page">{nav}
<main class="wrap"><section class="hero"><h1>{esc(h1)}</h1><p class="desc">{desc}</p></section>{body}{self.co_data()}</main>
{foot}</div>
<script>{(ASSETS / "script.js").read_text()}</script>
</body></html>'''
