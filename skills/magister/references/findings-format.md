# The findings file

One JSON file. The script checks it, does the math, and refuses anything it can't prove.

```json
{
  "lessons": [
    {
      "key": "cancel-screen-skip-next-month",
      "title": "Offer Skip next month on the cancel screen",
      "from": "HeySunday",
      "learned": "One or two plain sentences: what they tried and what happened, with the number.",
      "insight": "Optional: why it worked, as a short headline (under 10 words, no period), when the logs say why.",
      "result": {"value": "-40%", "what": "\u201cwhere is my order\u201d tickets in the first week", "log": "…", "quote": "the words holding that number"},
      "instruction": "What the other company's agents should now do, written to them, with the proof in one line.",
      "evidence": [
        {"log": "heysunday/2026-10-22-cancel-test-result", "quote": "exact words from that log"}
      ],
      "test_logs": ["heysunday/2026-10-01-cancel-test-setup", "heysunday/2026-10-22-cancel-test-result"],
      "to": [
        {
          "company": "Live it Up",
          "gap": "What this company does today, one or two plain sentences.",
          "evidence": [
            {"log": "live-it-up/2026-10-12-cancel-flow-review", "quote": "exact words from that log"}
          ],
          "money": {
            "what": "cancel attempts",
            "per_month":   {"value": 1200, "log": "live-it-up/…", "quote": "exact words holding this number"},
            "rate_now":    {"value": 0.10, "log": "live-it-up/…", "quote": "…"},
            "rate_proven": {"value": 0.25, "log": "heysunday/…",  "quote": "…"},
            "value_each":  {"value": 45,   "log": "live-it-up/…", "quote": "…"}
          }
        }
      ]
    }
  ],
  "repeats": [
    {
      "key": "win-back-emails",
      "title": "Win-back emails for people who cancelled",
      "what": "One or two plain sentences on what both built.",
      "built": {
        "HeySunday": ["heysunday/2026-10-05-win-back-emails-build"],
        "Live it Up": ["live-it-up/2026-11-03-win-back-emails-plan-and-draft"]
      }
    }
  ]
}
```

## Rules the script enforces

| Field | Rule |
|---|---|
| `key` | Short, lowercase, dashes. Stays the same on later runs so the lesson keeps its number and its shared status. |
| `from`, `company` | Exactly a company name from setup. A lesson never goes to the company it came from. |
| `log` | The id in [brackets] in the digest. `evidence` under the lesson must come from the `from` company; evidence under `to` from that company. |
| `quote` | Words copied from that log, in order. Spaces and capitals don't matter; every other character does. |
| `test_logs` | Optional, and only for a real test: two options compared against each other over time. The first and last session of that test; the script counts the days between them. A change that was shipped and then measured is not a test: leave this out. |
| `money` | Optional, all four numbers or none. `per_month`, `rate_now` and `value_each` are quoted from the receiving company's logs; `rate_proven` from the `from` company's. Rates are fractions (25% = 0.25). |
| `repeats.built` | At least two companies, each with every session that worked on it. The script works out who built first and counts the hours and lines of whoever built it again. |

What the script works out by itself, so never write it: dollars a month, days tested, hours, lines, lesson numbers, shared status.

**Wording** (in `title`, `learned`, `insight`, `gap` and `instruction`; quotes in `evidence` stay word for word):

- Every rate is a percentage that says what it is a percentage of: "keeps about 10% of users", "20% off kept 10% of
  customers", never "1 in 10" and never a bare "kept 10%".
- An offer, feature or screen option is in quotes and Title Case: "Skip Next Month", "Most Popular".
- **Every lesson has a clear value: never give vague information in the value section.**
  `money` when the logs give all four numbers (then no `result`: the page shows the money); otherwise `result`: the measured change at the `from` company, a
  number plus what it measures, quoted from its log (the script checks the number is in the quote). No money and no
  result means no clear value: it is not a lesson, and the report refuses it. Never write "not priced" or a value
  without a number.
- `learned` is two sentences and nothing after them: what was tried and for how long, then the lift it gave, led by
  how many times better ("HeySunday tested “Skip Next Month” against “20% Off” on its cancel screen for 21 days. “Skip
  Next Month” kept 2.5× as many cancelling customers as “20% Off”."). No third sentence about what happened next.
  On example data the report uses the signed-off words in `samples/copy-of-record.json`, whatever you write.
- The why goes in `insight`, never in `learned`, as a short headline the page puts above the lesson: "People cancelling a refill product have too much at home; they want a
  pause, not a lower price." Leave `insight` out when the logs don't say why.
