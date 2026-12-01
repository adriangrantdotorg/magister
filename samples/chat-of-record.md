<!--
The approved chat replies for the example data.
On example data the plugin prints these word for word; Claude relays them as its whole reply.
Only {page} (the learnings page's path) and {sent_at} (when the send ran) are filled in. Change a word only on purpose: these are the words of record.
Links are bare domains: the terminal prints a Markdown link's address twice.
-->

## question
How would you like to start?

## option: Try it on example data
2 real e-commerce brands, “Live it Up” and “HeySunday”, with 120 made-up logs.

## option: Use my own logs
your own Claude Code projects, grouped by company.

## after-run
I read 120 example logs, 60 from each company. Note that this is example data: the e-commerce brands are real, but the logs, tests and numbers aren’t. (A *log* is the record of one AI agent work session.)

The e-commerce brands are:
‣ “Live it Up” sells superfood powders by subscription (letsliveitup.com).
‣ “HeySunday” sells plastic-free laundry and dish detergent sheets by subscription (heysunday.com).

**Learning I: Reduce churn by offering a skipped month**
Insight → Cancelling customers want a pause, not a lower price.
Value → “Live it Up” can generate about $8.1K more a month.
- The Experiment: “HeySunday” tested “Skip Next Month” against “20% Off” on its cancel screen for 21 days.
- The Learning: the “Skip Next Month” CTA kept 2.5× as many cancelling customers as “20% Off”.
- The Value: **+$8,100 a month** for “Live it Up” (1,200 customers start to cancel each month × 15% more of them kept × $45 a month).

**Learning II: Reduce support tickets by texting when orders run late**
Insight → People like a heads-up when their order is about to be late.
Value → “HeySunday” can decrease daily tickets by about 14%.
- The Experiment: “Live it Up” started texting customers whenever an order runs 2 or more days late, with the new delivery date and the tracking link.
- The Learning: tickets asking “Where is my order?” fell 40% in the first week.
- The Value: **about 10 fewer tickets a day** for “HeySunday” (24 “Where is my order?” tickets a day × 40% fewer).

Learnings page → I opened it in your browser: `{page}`

Next step → say **`/magister send all`** to put both learnings to work, which should generate an estimated $8,100 more revenue a month for “Live it Up” and cut about 10 tickets a day for “HeySunday”. Their agents will pick up these instructions on next launch.

## after-send-all
**✓ Sent 2 learnings on {sent_at}**

Learning I → sent to “Live it Up”. On next launch, its agents will offer “Skip Next Month” on the cancel screen, which should generate an additional $8,100 a month.
Learning II → sent to “HeySunday”. On next launch, its agents will text customers when an order runs 2 or more days late, which should cut about 10 tickets a day.

Learnings page → both learnings now show as sent.
