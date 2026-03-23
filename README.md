# Expense Tracker Bot

A Telegram bot that logs your expenses from plain conversational messages — in English, Hindi, or whatever mix you naturally type.

---

## Why this exists

Every expense app has the same problem: it requires effort. You open the app, tap through categories, enter an amount, pick a date, hit save. That's four steps too many at 11pm after dinner. So people stop.

This bot lives where you already are — Telegram. You send a message the way you'd tell a friend: `biryani 180 lunch` or `kal petrol bhara 2000`. The bot understands it, logs it to your own Google Sheet, and gets out of the way. No UI to learn, no new habit to form.

---

## Features

- **Natural language logging** — understands English, Hindi, Hinglish, slang, and shortforms
- **Relative dates** — "kal", "yesterday", "parso", "last Friday" all resolve correctly
- **Split tracking** — log shared expenses and track your exact share
- **Budget alerts** — warns you at 80% and again when you exceed a category limit
- **Google Sheets backend** — your data lives in a spreadsheet you own and control
- **Daily summaries** — automatic morning message with a colour-coded breakdown
- **/undo command** — instantly delete the last logged entry if Claude got it wrong

---

## How it works

You just send messages. No special syntax required.

| You send | Bot replies |
|---|---|
| `biryani 180 lunch` | ✅ Logged! Biryani · INR 180.00 · Food · 2025-03-24 |
| `uber 650 yesterday office` | ✅ Logged! Uber · INR 650.00 · Transport · 2025-03-23 |
| `split 1200 dinner with priya and aman, aman paid` | ✅ Logged! Dinner · INR 1200.00 · Food · Split with Priya, Aman · Your share: INR 400.00 |
| `kal petrol bhara 2000` | ✅ Logged! Petrol · INR 2000.00 · Transport · 2025-03-23 |

If you're over 80% of a budget category, the bot appends a warning automatically.

---

## Setup

### Prerequisites

- Python 3.11+
- A Telegram bot token (from [@BotFather](https://t.me/BotFather))
- An Anthropic API key
- A Google Cloud service account with the Sheets and Drive APIs enabled

### 1. Clone and install

```bash
git clone https://github.com/tanmayjajo/try01.git
cd try01
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure environment variables

Copy `.env.example` to `.env` and fill in your values:

```bash
cp .env.example .env
```

| Variable | Description |
|---|---|
| `TELEGRAM_BOT_TOKEN` | Token from @BotFather |
| `ANTHROPIC_API_KEY` | Your Anthropic API key |
| `GOOGLE_SERVICE_ACCOUNT_JSON` | Full service account JSON as a single-line string (recommended) |
| `GOOGLE_SERVICE_ACCOUNT_FILE` | Path to service account JSON file (local dev alternative) |
| `SUMMARY_HOUR` | Hour (0–23) to send daily summaries. Default: `8` |
| `DEFAULT_CURRENCY` | Currency code shown in messages. Default: `INR` |
| `DEFAULT_TIMEZONE` | IANA timezone string. Default: `Asia/Kolkata` |

### 3. Set up your Google Sheet

1. Create a new Google Sheet at [sheets.google.com](https://sheets.google.com)
2. Share it with **Editor** access to your service account's `client_email`
3. Copy the Sheet ID from the URL — the long string between `/d/` and `/edit`

The bot creates an `Expenses` tab with headers automatically on first use.

### 4. Run locally

```bash
python main.py
```

Then in Telegram, send `/start` to your bot and follow the setup prompt.

---

## Tech stack

| Layer | Library |
|---|---|
| Telegram interface | python-telegram-bot 20.7 |
| AI parsing | Anthropic Claude Haiku (claude-haiku-4-5) |
| Google Sheets | gspread + google-auth |
| Scheduler | APScheduler |
| Environment | python-dotenv |
| Hosting | Railway (via `railway.toml`) |

---

## Roadmap

- **WhatsApp support** — same bot, available on WhatsApp via the Cloud API
- **Auto sheet creation** — bot creates and shares its own Google Sheet on first setup, zero manual steps
- **Multi-currency** — log in USD/EUR/AED and convert to a home currency automatically
- **Web dashboard** — read-only view of your spending trends, built from the same Google Sheet data
- **Receipt scanning** — send a photo of a bill and the bot parses it
- **Recurring expenses** — mark rent, subscriptions, and EMIs as recurring so they log themselves
