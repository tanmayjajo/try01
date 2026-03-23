# Onboarding Guide — Expense Tracker Bot

Follow these steps exactly to get your bot running end to end.

---

## Step 1 — Create your Google Sheet

1. Go to [sheets.google.com](https://sheets.google.com) and create a new blank spreadsheet.
2. Name it anything you like, e.g. **My Expenses 2026**.
3. Leave it empty — the bot will create the `Expenses` tab and headers automatically on first use.

---

## Step 2 — Share the sheet with the service account

The bot connects to Google Sheets using a **service account** (a non-human Google identity).
You need to give that account edit access to your sheet.

1. Open your `service_account.json` file (or the JSON string in your `GOOGLE_SERVICE_ACCOUNT_JSON` env var).
2. Find the `"client_email"` field. It looks like:
   ```
   bot-name@your-project.iam.gserviceaccount.com
   ```
3. In your Google Sheet, click **Share** (top right).
4. Paste that email address, set role to **Editor**, and click **Share**.
5. Uncheck "Notify people" if it appears.

---

## Step 3 — Find your Sheet ID

Your Sheet ID is the long string in the URL between `/d/` and `/edit`:

```
https://docs.google.com/spreadsheets/d/1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgVE2upms/edit
                                        ↑ this is your Sheet ID ↑
```

Copy and save this — you will need it in Step 5.

---

## Step 4 — Set your environment variables

Copy `.env.example` to `.env` and fill in the real values:

```bash
cp .env.example .env
```

| Variable | Where to get it |
|---|---|
| `TELEGRAM_BOT_TOKEN` | From [@BotFather](https://t.me/BotFather) on Telegram — create a new bot with `/newbot` |
| `ANTHROPIC_API_KEY` | From [console.anthropic.com](https://console.anthropic.com) → API Keys |
| `GOOGLE_SERVICE_ACCOUNT_JSON` | The full contents of your `service_account.json` file, on one line |
| `SUMMARY_HOUR` | Hour (0–23) in your timezone to receive the daily summary (default: 8) |
| `DEFAULT_CURRENCY` | Your currency code, e.g. `INR`, `USD` (default: INR) |
| `DEFAULT_TIMEZONE` | Your timezone, e.g. `Asia/Kolkata`, `America/New_York` (default: Asia/Kolkata) |

> **Tip for `GOOGLE_SERVICE_ACCOUNT_JSON`:** Run this to get the JSON on a single line:
> ```bash
> cat service_account.json | python3 -m json.tool --compact
> ```
> Then paste that output as the value in `.env`.

---

## Step 5 — Start the bot and register yourself

```bash
pip install -r requirements.txt
python main.py
```

Then open Telegram and:

1. Search for your bot by the username you set in BotFather.
2. Send `/start`
3. The bot explains that it needs your Sheet ID.
4. Send:
   ```
   /setup 1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgVE2upms
   ```
   (replace with your actual Sheet ID from Step 3)
5. The bot verifies access and replies with a confirmation.

---

## Step 6 — Check your budgets

Default budgets are set automatically when you register:

| Category | Default Budget |
|---|---|
| Food | ₹5,000 |
| Transport | ₹2,000 |
| Entertainment | ₹3,000 |
| Shopping | ₹4,000 |
| Health | ₹2,000 |
| Utilities | ₹1,500 |
| Rent | ₹15,000 |
| Other | ₹2,000 |

To see your current budgets, send `/budget`.

To change a budget, edit `data/users.json` directly and update the value under your Telegram ID.
Find your Telegram ID by sending `/start` — the bot logs it on the server.

---

## Step 7 — Send your first expenses

Try these three messages to verify everything works end to end:

**Test 1 — Basic expense**
```
chai 20
```
Expected: bot logs ₹20 under Food, replies with confirmation.

**Test 2 — Hindi/English mix with relative date**
```
kal petrol bhara 1500
```
Expected: bot logs ₹1,500 under Transport for yesterday's date.

**Test 3 — Split expense**
```
split 900 dinner with priya and aman
```
Expected: bot logs ₹900 total, my_share = ₹300 (split 3 ways), split_with = ["priya", "aman"].

---

## Useful commands

| Command | What it does |
|---|---|
| `/summary` | This month's spending by category vs budget |
| `/budget` | View your monthly budget limits |
| `/undo` | Delete the last expense you logged |
| `/help` | Show example message formats |

---

## Troubleshooting

**"Couldn't access that sheet"** during `/setup`
→ The service account email is not added as Editor on the sheet. Redo Step 2.

**Bot doesn't reply at all**
→ Check `TELEGRAM_BOT_TOKEN` is correct and the bot is running (`python main.py`).

**Wrong category**
→ Send `/undo`, then resend the message with the category spelled out, e.g. `chai 20 Food`.

**Date is wrong**
→ Send `/undo`, then include the date explicitly, e.g. `chai 20 2026-03-15`.
