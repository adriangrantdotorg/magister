# 🏛️📜 Magister

![Magister Banner](banner.png)

> The optimization engine for Agent-run businesses

Magister is a Claude Plugin that enables AI-Agent run businesses to learn from each other. Now every experiment becomes new revenue and faster builds across your entire portfolio of autonomous businesses.

[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE.txt)
[![Claude Code Plugin](https://img.shields.io/badge/Claude%20Code-Plugin-D97757.svg)](https://code.claude.com/docs/en/plugins)
[![Live Demo](https://img.shields.io/badge/Live%20Demo-magister.adriangrant.org-C9A45C.svg)](https://magister.adriangrant.org)
[![Version](https://img.shields.io/github/v/release/adriangrantdotorg/magister?color=orange&label=Version)](https://github.com/adriangrantdotorg/magister/releases)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](https://github.com/adriangrantdotorg/magister/pulls)

https://github.com/user-attachments/assets/8ba8e0da-e2d0-42b6-b3fa-9852bc5d6722

## ⬇️ Why Install?

- 💸 **$0 added cost** — runs on the Claude Code you already use, no API key
- 🔒 **Nothing leaves your computer** — your logs are read where they sit
- 💵 **A dollar figure on each learning** — counted from your logs, never guessed

| 🧩 The work | 😩 Without Magister | 😌 With Magister |
| --- | --- | --- |
| 📖 Finding what worked | Dig through every agent's logs yourself | **Automatically done for you** |
| 🧪 Testing an idea across companies | Each company runs the same test again, on its own | **One company tests, every company learns** |
| ✍️ Rolling out a win | Rewrite it by hand into each company's agent files | **One command sends it everywhere** |
| 💵 Knowing what a win is worth elsewhere | Qualitative — you have to guess | **Quantitative — counted from that company's own numbers** |

## ✨ Features

Magister reads each company's logs to determine what learnings are valuable enough to extract and replicate across your portfolio.

- 🎯 **Only learnings that really happened** — each is checked word for word against both companies' logs
- 💵 **Know what it's worth before you roll it out** — priced with the other company's own numbers
- 🚀 **Roll it out with one command** — each learning goes to every company it can help
- ↩️ **Change your mind anytime** — one command takes it back out, files exactly as before
- 📄 **One page per run** — each learning's experiment, result and value, ready to share

| | **Magister** | [Mem0](https://mem0.ai/pricing) | [Langfuse](https://langfuse.com/pricing) | [LangSmith](https://www.langchain.com/pricing) |
| --- | :---: | :---: | :---: | :---: |
| 💰 Price | **Free** | $0–custom | $0–2,499/mo | $0–39/seat/mo |
| 🏢 Learns across companies | ✅ | ❌ | ❌ | ❌ |
| ✍️ Updates agent instructions itself | ✅ | ⚠️ | ❌ | ⚠️ |
| 🔑 No account or key | ✅ | ❌ | ❌ | ❌ |
| 🔓 Open source | ✅ | ✅ | ✅ | ❌ |

<sub>✅ yes · ⚠️ partly · ❌ no · checked 11-30-26</sub>

## 🚀 Installation

Needs **[Claude Code](https://code.claude.com)** and Python 3, nothing else. Tested on macOS.

```text
/plugin marketplace add adriangrantdotorg/magister
/plugin install magister@magister
/magister
```

`/magister` is short for `/magister:magister`; type the long form only if another plugin or skill is also called `magister`.

## 💡 Usage

### 🧪 Demo mode: example data

| You say | What happens |
| --- | --- |
| `/magister`, then pick **Try it on example data** | Magister runs in demo mode on 2 real e-commerce brands, [Live it Up](https://letsliveitup.com/) and [HeySunday](https://www.heysunday.com/), with 120 made-up logs, so you can see a full run. Nothing of yours is read or changed. |
| `/magister send all` | Learning I goes to Live it Up and Learning II to HeySunday, in their **example instructions files**, which live in Magister's own folder. |
| `/magister unsend all` | Both example learnings **taken back out**. |

### 🚀 Production mode: your own logs

| You say | What happens |
| --- | --- |
| `/magister`, then pick **Use my own logs** | Say which of your Claude Code projects belong to which company. Magister reads each company's agent logs, finds what one company proved that another hasn't tried, and opens a **learnings page** in your browser: the experiment, the result, and what it's worth to the company that can use it next. |
| `/magister send learning 1 to <company>` | Just that learning is **added to that company's instructions file**; the others wait |
| `/magister unsend learning 1` | That one learning is **taken back out** of every company it was sent to; the others stay |
| `/magister send all` | Each learning is **added to the instructions file** of every company it helps; its agents use it from their next session |
| `/magister unsend all` | Every sent learning **taken back out**, the files exactly as before |

<div align="center">
  <sub>Built with ❤️ for the AI agent community 🦾</sub>
</div>
