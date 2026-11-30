#!/usr/bin/env python3
"""Writes the example logs in samples/: 60 agent sessions for each of two brands.

Every number in them is made up (Example data). The logs use the same line format as
Claude Code's own session files, so the counting script reads them exactly like real ones.
Run it again and it writes the same files, byte for byte.

    python3 tools/make_samples.py
"""
import json
import math
import random
import shutil
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "samples"

GENERIC_STEPS = [
    "Read the current version and the notes from the last session.",
    "Checked it against the brand voice guide.",
    "Drafted the change and compared it with what is live.",
    "Ran the preview and looked for anything broken.",
    "Tightened the wording and removed a repeated line.",
    "Checked the numbers against the store dashboard export.",
    "Saved the work and noted what is left.",
]

LINE_BANK = {
    "email": [
        "<tr><td class=\"pad\">", "  <h1>{{ headline }}</h1>", "  <p>{{ body_line }}</p>",
        "  <a class=\"button\" href=\"{{ link }}\">{{ button_label }}</a>", "</td></tr>",
        "{% if customer.first_name %}Hi {{ customer.first_name }},{% endif %}",
        "<p class=\"small\">You can change or pause your plan any time.</p>",
    ],
    "liquid": [
        "<div class=\"cancel-offer\">", "  <h2>{{ offer.title }}</h2>", "  <p>{{ offer.detail }}</p>",
        "  <button data-offer=\"{{ offer.id }}\">{{ offer.button }}</button>", "</div>",
        "{% assign plan = customer.subscription %}",
    ],
    "py": [
        "def run(rows):", "    kept = [r for r in rows if r.ok]", "    return len(kept) / max(len(rows), 1)",
        "", "for row in export:", "    totals[row.sku] += row.units", "report.write(totals)",
    ],
    "md": [
        "## This week", "- Spend, orders and cost per order are in the table below.", "- One change made, one thing to watch.",
        "", "| Channel | Spend | Orders |", "|---|---|---|", "| Meta | see export | see export |",
    ],
}


def kind_of(path):
    if path.endswith((".html", ".mjml")):
        return "email"
    if path.endswith(".liquid"):
        return "liquid"
    if path.endswith(".py"):
        return "py"
    return "md"


def body(path, n):
    bank = LINE_BANK[kind_of(path)]
    return "\n".join(bank[i % len(bank)] for i in range(n))


def session(brand, date, hour, slug, ask, final, minutes, lines=0, files=(), steps=()):
    """One session file. `minutes` and `lines` come out exact when the script counts them."""
    cwd = f"/work/{brand}"
    sid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"{brand}/{date}/{slug}"))
    y, m, d = (int(x) for x in date.split("-"))
    t0 = datetime(y, m, d, hour, 0, tzinfo=timezone.utc)
    n = max(2, math.ceil(minutes / 4))          # gaps of 4 minutes or less
    gap = timedelta(minutes=minutes) / n
    middle = n - 1
    texts = list(steps) + GENERIC_STEPS
    files = list(files)
    share = [lines // len(files)] * len(files) if files else []
    if files:
        share[0] += lines - sum(share)
    events = [("user", [{"type": "text", "text": ask}])]
    write_at = {}
    for i, f in enumerate(files):
        write_at.setdefault(min(middle - 1, 1 + i * max(1, middle // max(len(files), 1))), []).append((f, share[i]))
    for i in range(middle):
        content = [{"type": "text", "text": texts[i % len(texts)]}]
        for f, k in write_at.get(i, []):
            content.append({"type": "tool_use", "id": f"toolu_{sid[:8]}_{i}", "name": "Write",
                            "input": {"file_path": f"{cwd}/{f}", "content": body(f, k)}})
        events.append(("assistant", content))
    events.append(("assistant", [{"type": "text", "text": final}]))
    out = []
    for i, (role, content) in enumerate(events):
        out.append(json.dumps({
            "type": role, "sessionId": sid, "cwd": cwd,
            "timestamp": (t0 + gap * i).strftime("%Y-%m-%dT%H:%M:%S.000Z"),
            "message": {"role": role, "content": content},
        }, ensure_ascii=False))
    path = OUT / brand / "logs" / f"{date}-{slug}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(out) + "\n")


def weeks(first, count, step=7):
    y, m, d = (int(x) for x in first.split("-"))
    day = datetime(y, m, d)
    return [(day + timedelta(days=step * i)).strftime("%Y-%m-%d") for i in range(count)]


def recurring(brand, product, wismo):
    for date in weeks("2026-09-21", 8):
        r = random.Random(f"{brand}{date}ads")
        spend, orders = r.randint(180, 260) * 100, r.randint(900, 1400)
        session(brand, date, 13, "weekly-ads-report",
                f"Pull last week's ad numbers for {product} and write the weekly report.",
                f"Report written. Spend ${spend:,}, {orders:,} orders, ${spend / orders:.2f} per order. "
                f"Paused the weakest ad set and left the rest alone.",
                r.randint(18, 30), r.randint(20, 34), ["reports/ads-weekly.md"])
    for date in weeks("2026-09-23", 8):
        r = random.Random(f"{brand}{date}stock")
        session(brand, date, 14, "restock-check",
                "Check stock against the last four weeks of sales and flag anything that runs out in 30 days.",
                f"{r.randint(1, 3)} items flagged, purchase order drafted for the supplier. Nothing is out of stock today.",
                r.randint(12, 22), r.randint(10, 22), ["ops/restock.py"])
    for date in weeks("2026-09-25", 8):
        r = random.Random(f"{brand}{date}support")
        tickets = r.randint(420, 520)
        session(brand, date, 15, "support-inbox-sweep",
                "Go through this week's support inbox, answer what you can and summarize the rest.",
                wismo(r, tickets), r.randint(30, 44), r.randint(8, 16), ["support/weekly-summary.md"])
    for date in weeks("2026-09-29", 4, 14):
        r = random.Random(f"{brand}{date}reviews")
        session(brand, date, 16, "reviews-digest",
                "Read the new product reviews and pull out what people praise and what they complain about.",
                f"{r.randint(60, 140)} new reviews read. Most praise: easy to use. Most complaints: shipping time. "
                f"Three quotes saved for the product page.",
                r.randint(14, 24), r.randint(12, 20), ["reports/reviews.md"])


def one_offs(brand, rows):
    for date, slug, ask, final, minutes, lines, f in rows:
        session(brand, date, 17, slug, ask, final, minutes, lines, [f])


def heysunday():
    b = "heysunday"

    def wismo(r, tickets):
        pct = r.randint(34, 38)
        return (f"{tickets} tickets this week. The top ticket type is still \"where is my order\", {pct}% of all tickets, "
                f"and each one is answered by hand after looking up the tracking page. Everything else is answered.")

    recurring(b, "the laundry and dish sheets", wismo)

    # The cancel screen: what HeySunday tested and learned.
    session(b, "2026-09-28", 10, "cancel-screen-audit",
            "Look at what happens when a Subscribe & Save customer presses Cancel. What do we offer and how many stay?",
            "Today the cancel screen offers 20% off the next order. Of the customers who start to cancel, "
            "it keeps about 1 in 10. The other 9 cancel. I recommend testing a different offer.",
            40, 24, ["notes/cancel-screen-audit.md"],
            ["Opened the cancel screen as a test customer.", "Pulled 90 days of cancel attempts from the subscription export."])
    session(b, "2026-10-01", 10, "cancel-test-setup",
            "Set up a test on the cancel screen: half see 20% off, half see Skip next month.",
            "Test is live as of today. Half of cancel attempts see 20% off the next order. The other half see "
            "\"Skip next month\": no delivery and no charge that month, then deliveries start again. "
            "I will check in weekly and call it after 21 days.",
            75, 96, ["theme/cancel-offer.liquid", "ops/cancel_test.py"],
            ["Built the Skip next month offer: no delivery and no charge for one month.", "Split cancel attempts 50/50 by customer id."])
    session(b, "2026-10-08", 10, "cancel-test-check-in",
            "How is the cancel screen test doing after one week?",
            "One week in. Skip next month is ahead, but the numbers are still small. Leaving the test running.",
            15, 0, [])
    session(b, "2026-10-15", 10, "cancel-test-check-in",
            "Cancel screen test: two weeks in. Anything to report?",
            "Two weeks in. Skip next month is still clearly ahead. One more week and the result is safe to call.",
            15, 0, [])
    session(b, "2026-10-22", 10, "cancel-test-result",
            "The cancel screen test has run 21 days. Call it.",
            "Result after 21 days: \"Skip next month\" keeps 1 in 4 customers who start to cancel. "
            "\"20% off\" keeps 1 in 10. Customers who skipped were charged again the month after, as normal. "
            "Lesson: people who cancel a refill product usually have too much of it at home. They want a pause, not a lower price.",
            35, 28, ["notes/cancel-test-result.md"],
            ["Pulled both groups from the subscription export.", "Checked that skipped customers were charged again the month after."])
    session(b, "2026-10-23", 10, "cancel-screen-ship",
            "Ship Skip next month to everyone on the cancel screen.",
            "Done. Every customer who starts to cancel now sees Skip next month first. The 20% off offer is removed.",
            25, 18, ["theme/cancel-offer.liquid"])

    # Win-back emails: HeySunday built them first.
    session(b, "2026-10-05", 11, "win-back-emails-build",
            "Build a win-back email series for customers who cancelled their subscription: three emails over 30 days.",
            "Three win-back emails drafted: day 3 (what changed), day 14 (a customer story), day 30 (come back offer). "
            "Templates are in emails/win-back/. Next: wire them to the cancel event.",
            110, 150, ["emails/win-back/day-3.html", "emails/win-back/day-14.html", "emails/win-back/day-30.html"],
            ["Wrote the day 3 email.", "Wrote the day 14 email around a customer story.", "Wrote the day 30 come back offer."])
    session(b, "2026-10-06", 11, "win-back-emails-wire-up",
            "Wire the win-back emails to the cancel event and send a test to the team inbox.",
            "Win-back series is live: it starts 3 days after a cancellation. Test sends looked right on phone and desktop.",
            100, 110, ["emails/win-back/flow.py", "emails/win-back/day-3.html"])

    one_offs(b, [
        ("2026-09-22", "dish-sheet-page-copy", "Rewrite the dish sheet product page so the first screen says what it is and why.", "New first screen is live: one line on what it is, three reasons, one photo. Old copy saved.", 35, 42, "theme/product-dish.liquid"),
        ("2026-09-24", "holiday-bundle-plan", "Plan a holiday bundle: what goes in, the price, when it goes live.", "Bundle plan written: laundry plus dish sheets, live 11-16-26. Waiting on a price decision.", 28, 30, "notes/holiday-bundle.md"),
        ("2026-09-30", "faq-refresh", "Update the FAQ with the ten questions support gets most.", "FAQ updated with ten new answers, written from real tickets.", 26, 38, "theme/faq.liquid"),
        ("2026-10-02", "amazon-listing-check", "Compare our store prices with our Amazon listing and flag mismatches.", "Two mismatches found and fixed. Prices now match on both.", 18, 12, "ops/price_check.py"),
        ("2026-10-07", "blog-dishwasher-filter", "Write a blog post on cleaning a dishwasher filter, step by step.", "Post drafted, 1,100 words with six steps. Ready for a photo.", 42, 64, "blog/dishwasher-filter.md"),
        ("2026-10-09", "referral-banner", "Add a banner for the $10 referral credit to the cart.", "Banner is live in the cart. It shows only when a referral link was used.", 22, 26, "theme/cart-banner.liquid"),
        ("2026-10-12", "scholarship-page", "Update the Green Minds Scholarship page with the next deadline.", "Page updated with the next deadline and a shorter form.", 16, 14, "theme/scholarship.liquid"),
        ("2026-10-13", "ad-creative-batch", "Write five new ad variations for the laundry sheets.", "Five variations written. Two lead with no plastic jugs, three with stain removal.", 30, 36, "ads/laundry-batch-7.md"),
        ("2026-10-16", "shipping-rates-review", "Check whether free shipping at two packs still makes sense.", "It does. Most orders are already two packs or more. No change.", 20, 10, "notes/shipping-rates.md"),
        ("2026-10-19", "product-photos-alt-text", "Add alt text to every product photo.", "Alt text added to 84 photos.", 24, 84, "theme/alt-text.md"),
        ("2026-10-20", "subscription-export-fix", "The nightly subscription export failed twice this week. Find out why.", "Cause found: a timeout on large exports. Split the export into two parts and it has run clean since.", 38, 40, "ops/subscription_export.py"),
        ("2026-10-26", "review-request-timing", "When should we ask for a review after delivery?", "Moved the review request from day 3 to day 10, after a first wash cycle or two.", 18, 8, "emails/review-request.html"),
        ("2026-10-27", "money-back-wording", "Make the money-back guarantee wording clearer on the product page.", "Wording is clearer: first order covered, up to two packs refunded.", 14, 10, "theme/guarantee.liquid"),
        ("2026-10-29", "landing-page-speed", "The landing page is slow on phones. Fix the worst of it.", "Largest image now loads in the right size. Page shows about a second sooner on phones.", 44, 30, "theme/landing.liquid"),
        ("2026-10-30", "stain-guide", "Write a stain guide: grass, wine, oil, clay.", "Stain guide written with four sections. Linked from the laundry page.", 36, 58, "blog/stain-guide.md"),
        ("2026-11-02", "wholesale-inquiry-replies", "Answer the open wholesale inquiries.", "Six inquiries answered with the price sheet. Two asked for samples.", 22, 12, "support/wholesale.md"),
        ("2026-11-03", "holiday-bundle-build", "Build the holiday bundle page.", "Bundle page built and hidden until 11-16-26.", 46, 70, "theme/holiday-bundle.liquid"),
        ("2026-11-05", "ad-landing-match", "Make sure each ad leads to a page that repeats its promise.", "Three ads pointed at the home page. They now point at pages that match.", 20, 6, "ads/landing-map.md"),
        ("2026-11-09", "unsubscribe-footer", "Check that every email has a working unsubscribe link.", "All 14 emails checked. One footer was missing the link and is fixed.", 16, 4, "emails/footer.html"),
        ("2026-11-10", "black-friday-plan", "Plan Black Friday: offer, dates, emails.", "Plan written: one offer, three emails, early access for subscribers.", 34, 40, "notes/black-friday.md"),
        ("2026-11-12", "gift-note-option", "Add a gift note option at checkout.", "Gift note field is live at checkout and prints on the packing slip.", 30, 34, "theme/gift-note.liquid"),
        ("2026-11-16", "holiday-bundle-launch", "Launch the holiday bundle.", "Bundle is live. First orders came in within the hour.", 14, 4, "theme/holiday-bundle.liquid"),
        ("2026-11-17", "search-terms-report", "Which search terms bring buyers, and which only bring visitors?", "Report written. Plastic-free terms bring buyers. General cleaning tips bring visitors only.", 26, 28, "reports/search-terms.md"),
        ("2026-11-19", "black-friday-emails", "Write the three Black Friday emails.", "Three emails written and scheduled.", 40, 90, "emails/black-friday.html"),
    ])


def liveitup():
    b = "liveitup"

    def wismo(r, tickets):
        return (f"{tickets} tickets this week, all answered. Billing questions are the largest group. "
                f"Two product questions were added to the FAQ.")

    recurring(b, "the superfood powders", wismo)

    # The cancel screen: Live it Up still uses the offer HeySunday dropped.
    session(b, "2026-10-12", 10, "cancel-flow-review",
            "Review our cancel flow. How many subscribers try to cancel each month, and how many do we keep?",
            "About 1,200 subscribers start to cancel each month. The cancel screen offers 20% off the next order "
            "and keeps about 1 in 10 of them. The subscription is $45 a month. No other offer has been tried.",
            45, 26, ["notes/cancel-flow-review.md"],
            ["Opened the cancel screen as a test subscriber.", "Counted cancel attempts for the last three months."])
    session(b, "2026-11-09", 10, "churn-report",
            "Write the monthly churn report and suggest what to try next on the cancel screen.",
            "Churn report written. The cancel screen still offers 20% off and still keeps about 1 in 10. "
            "Suggested next step: test a bigger discount, 30% off, starting in December.",
            38, 30, ["reports/churn-november.md"])

    # Win-back emails: built again from nothing, a month after HeySunday.
    session(b, "2026-11-03", 11, "win-back-emails-plan-and-draft",
            "We have no emails for people who cancelled. Build a win-back series from scratch.",
            "Planned a three-email win-back series and drafted the first two. No earlier work to start from, "
            "so the structure, timing and templates are all new.",
            120, 150, ["emails/winback/email-1.html", "emails/winback/email-2.html"],
            ["Researched how win-back series are usually timed.", "Tried two structures before settling on three emails."])
    session(b, "2026-11-04", 11, "win-back-emails-third-email",
            "Finish the win-back series: third email and the timing.",
            "Third email written. Timing set to day 3, day 14 and day 30 after a cancellation.",
            120, 140, ["emails/winback/email-3.html", "emails/winback/timing.py"])
    session(b, "2026-11-05", 11, "win-back-emails-wire-up",
            "Connect the win-back emails to cancellations and test them.",
            "Win-back series is live. It took three sessions to build because everything was new.",
            120, 130, ["emails/winback/flow.py", "emails/winback/email-1.html"])

    # Late-order texts: what Live it Up learned, and HeySunday has not used.
    session(b, "2026-10-19", 10, "late-order-texts-setup",
            "Too many people write in asking where their order is. Text customers ourselves when an order runs late.",
            "Live as of today: when an order is 2 or more days late, the customer gets a text with the new delivery date "
            "and the tracking link, before they have to ask.",
            70, 88, ["ops/late_order_texts.py", "support/late-order-text.md"],
            ["Read the carrier feed for orders running 2 or more days late.", "Wrote the text: new date, tracking link, one line of apology."])
    session(b, "2026-10-26", 10, "late-order-texts-result",
            "Did the late-order texts change anything?",
            "Yes. In the first week, \"where is my order\" tickets fell 40%. Customers who got the text almost never wrote in. "
            "Lesson: tell people an order is late before they ask.",
            20, 12, ["notes/late-order-texts-result.md"])

    one_offs(b, [
        ("2026-09-22", "greens-page-copy", "Rewrite the greens powder page so the benefits come first.", "New page is live with three benefits up top and the ingredient list below.", 36, 44, "theme/product-greens.liquid"),
        ("2026-09-24", "quiz-flow", "Build a short quiz that recommends a powder.", "Four-question quiz built. It ends on one recommended product.", 48, 72, "theme/quiz.liquid"),
        ("2026-09-28", "ingredient-glossary", "Write a plain glossary of our ingredients.", "Glossary written: 22 ingredients, one or two sentences each.", 34, 50, "blog/ingredients.md"),
        ("2026-09-30", "influencer-brief", "Write a brief for the creators we send product to.", "Brief written: what to show, what not to claim, two example hooks.", 24, 26, "ads/creator-brief.md"),
        ("2026-10-01", "label-claims-check", "Check every product page claim against the label.", "Three claims reworded to match the label exactly.", 30, 14, "notes/claims-check.md"),
        ("2026-10-05", "subscription-box-insert", "Write the card that goes in the first subscription box.", "Insert card written: how to mix it, when to take it, how to change your plan.", 18, 16, "ops/box-insert.md"),
        ("2026-10-06", "ad-creative-batch", "Write six new ad variations for the greens powder.", "Six variations written. Taste is the lead in four of them.", 28, 34, "ads/greens-batch-4.md"),
        ("2026-10-08", "flavor-survey", "Survey subscribers about a new flavor.", "Survey sent to 5,000 subscribers. Results due in a week.", 20, 18, "emails/flavor-survey.html"),
        ("2026-10-13", "checkout-upsell", "Add a one-click add-on at checkout.", "Shaker bottle add-on is live at checkout.", 32, 36, "theme/checkout-addon.liquid"),
        ("2026-10-15", "flavor-survey-results", "Summarize the flavor survey.", "1,140 answers. Berry leads, citrus second. Summary sent.", 22, 20, "reports/flavor-survey.md"),
        ("2026-10-16", "recipe-post", "Write three smoothie recipes for the blog.", "Three recipes written with photos requested.", 30, 46, "blog/smoothies.md"),
        ("2026-10-20", "billing-date-change", "Let subscribers move their billing date themselves.", "Subscribers can now pick a new billing date from their account page.", 46, 58, "theme/account-billing.liquid"),
        ("2026-10-21", "welcome-email-refresh", "Refresh the welcome email.", "Welcome email is shorter and leads with how to mix the first serving.", 24, 30, "emails/welcome.html"),
        ("2026-10-23", "black-friday-early-access", "Set up Black Friday early access for subscribers.", "Early access page built and hidden until launch day.", 40, 52, "theme/early-access.liquid"),
        ("2026-10-27", "page-speed", "The home page is slow on phones. Fix the worst of it.", "Video no longer loads until tapped. Page shows faster on phones.", 38, 22, "theme/home.liquid"),
        ("2026-10-29", "returns-policy", "Make the returns policy easier to read.", "Policy rewritten in plain words, same terms.", 16, 20, "theme/returns.liquid"),
        ("2026-10-30", "ad-landing-pages", "Build a landing page for the taste ads.", "Landing page built. It repeats the ad's promise in the first line.", 42, 60, "theme/landing-taste.liquid"),
        ("2026-11-02", "review-widget", "Show reviews higher on the product page.", "Reviews now sit right under the price.", 18, 12, "theme/reviews.liquid"),
        ("2026-11-06", "email-list-cleanup", "Remove addresses that have not opened an email in a year.", "9,400 addresses removed. Open rate should read truer from now on.", 20, 16, "ops/list_cleanup.py"),
        ("2026-11-10", "gift-subscriptions", "Add gift subscriptions.", "Gift subscriptions are live: 3 or 6 months, paid up front.", 50, 76, "theme/gift-subscription.liquid"),
        ("2026-11-11", "black-friday-emails", "Write the Black Friday emails.", "Four emails written and scheduled.", 40, 96, "emails/black-friday.html"),
        ("2026-11-12", "site-search", "Improve the site search for ingredient names.", "Search now finds products by ingredient.", 28, 30, "theme/search.liquid"),
        ("2026-11-16", "bundle-builder", "Let customers build a bundle of three powders.", "Bundle builder is live with a 10% bundle price.", 52, 80, "theme/bundle-builder.liquid"),
        ("2026-11-17", "creator-results", "Which creators brought orders?", "Report written. Four of eleven creators brought most of the orders.", 24, 26, "reports/creators.md"),
        ("2026-11-19", "early-access-launch", "Open Black Friday early access.", "Early access is open to subscribers.", 12, 4, "theme/early-access.liquid"),
    ])


INSTRUCTIONS = {
    "heysunday": "# HeySunday: instructions for agents\n\nPlastic-free laundry and dish sheets, sold as Subscribe & Save.\n\n"
                 "- Write plainly and warmly. No hype.\n- Never claim more than the label says.\n"
                 "- Save notes in `notes/` and reports in `reports/`.\n",
    "liveitup": "# Live it Up: instructions for agents\n\nSuperfood powders, sold by subscription.\n\n"
                "- Lead with taste and how it fits a morning.\n- Every health claim must match the label word for word.\n"
                "- Save notes in `notes/` and reports in `reports/`.\n",
}

COMPANIES = [
    {"name": "HeySunday", "folder": "heysunday"},
    {"name": "Live it Up", "folder": "liveitup"},
]


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    heysunday()
    liveitup()
    for folder, text in INSTRUCTIONS.items():
        (OUT / folder / "CLAUDE.md").write_text(text)
    (OUT / "companies.json").write_text(json.dumps(COMPANIES, indent=2) + "\n")
    (OUT / "README.md").write_text(
        "# Example data\n\nEvery log in this folder is made up to show how the tool works. The brand names are real "
        "companies; the numbers, tests and results are not theirs.\n\nRebuild with `python3 tools/make_samples.py`.\n")
    for c in COMPANIES:
        n = len(list((OUT / c["folder"] / "logs").glob("*.jsonl")))
        print(f"{c['name']}: {n} logs")


if __name__ == "__main__":
    main()
