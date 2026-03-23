# INTERNALS — How This Bot Works (for the non-technical founder)

This document is written for you specifically. Not for other developers — for you. It will explain everything from the big picture down to individual files, using plain English. Every time I introduce a technical term, I'll define it on the spot.

---

## The Big Picture

Imagine you have a very smart assistant sitting inside Telegram. You send it a message. It reads that message, figures out what you spent money on, and writes a row into your Google Sheet. Then it tells you what it logged. That's the entire product.

Here's the full picture, end to end:

```
You (in Telegram)
     ↓  sends message
Telegram's servers
     ↓  delivers it to our bot
Our bot (running on Railway)
     ↓  passes text to Claude AI
Claude AI (Anthropic's servers)
     ↓  returns structured data (date, amount, category...)
Our bot
     ↓  writes a row to your Google Sheet
Google Sheets (Google's servers)
     ↓  confirms write
Our bot
     ↓  sends you a confirmation reply
You (in Telegram)
```

Five services talk to each other every time you send a message. Our code is the coordinator in the middle — it doesn't do the AI thinking, and it doesn't store the data. It just connects everything together.

---

## Key Terms Defined

**API** — A way for two programs to talk to each other over the internet. When our bot "calls the Anthropic API", it means our code is sending a message to Anthropic's servers and getting a reply back, the same way you'd call a phone number and wait for an answer.

**Bot token** — A secret password that proves to Telegram "I am allowed to act as this bot". Telegram gives you one when you create a bot with @BotFather. Anyone who has this token can control your bot, so it must never be shared or committed to GitHub.

**API key** — Same concept, but for Anthropic. It's a secret string that lets our code use Claude. Anthropic charges money based on how much it's used, which is why it must be kept private.

**Service account** — A special Google "robot user" that your code can log in as. Instead of using your personal Google account, you create a service account, give it a `client_email` like `bot@yourproject.iam.gserviceaccount.com`, and share your Google Sheet with that email. Your code logs in as this robot to read and write the sheet.

**Environment variable** — A setting that lives outside your code, in the server's environment. Instead of writing your bot token directly in the code (dangerous — it would end up on GitHub), you store it in a variable called `TELEGRAM_BOT_TOKEN`. The code reads it at runtime. Think of them as the "settings" file for your server.

**JSON** — A text format for structured data. It looks like `{"name": "Tanmay", "amount": 180}`. Every Google service account is stored as a JSON file with about 15 fields in it.

**Polling** — Our bot constantly asks Telegram "any new messages for me?" every second or so. This is how it receives messages without Telegram needing to know our server's address. It's simpler than the alternative (webhooks) and works perfectly for this use case.

**Library / Package** — Someone else's pre-written code that we use. `python-telegram-bot` is a library that handles all the complicated Telegram communication so we don't have to write it ourselves.

---

## What Railway Is and Why We Need It

Right now, if you run the bot on your laptop, it works — but only while your laptop is open and connected to the internet. Close the laptop, the bot dies. Someone texts it at 3am, nothing happens.

**Railway** is a hosting platform. Think of it as renting a computer that is always on, always connected, and never closes the lid. You push your code to GitHub, tell Railway "run this", and it stays running 24/7 without you doing anything.

Railway also:
- Stores your environment variables (bot tokens, API keys) securely
- Restarts your bot automatically if it crashes
- Shows you logs so you can see what's happening in real time
- Charges roughly $5/month for a small bot like this

The `railway.toml` file in your project tells Railway: "build this with Python, start it by running `python main.py`, and restart up to 5 times if it crashes."

---

## File-by-File Walkthrough

### `main.py` — The Front Door

**What it does:** This is the entry point. When Railway runs `python main.py`, this is the file that starts everything.

**When it runs:** Once, when the bot boots up. It stays running forever after.

**What goes in:** Nothing — it reads its own configuration.

**What comes out:** A running bot that listens for Telegram messages.

**What it does step by step:**
1. Sets up logging (so you can see what's happening in Railway's log viewer)
2. Connects to Telegram using your bot token
3. Registers all the commands (`/start`, `/setup`, `/undo`, etc.) and tells Telegram "when you receive one of these, call this function"
4. Registers a catch-all handler: "any text message that isn't a command, send to `handle_message`"
5. Starts a scheduler that will fire once a day at `SUMMARY_HOUR` to send everyone their daily summary
6. Starts polling Telegram for new messages

**Real example:** Railway runs `python main.py`. The bot logs "Bot is running". You send `biryani 180` to it on Telegram. Telegram delivers the message to the bot. `main.py`'s catch-all handler picks it up and passes it to `bot/handlers.py`.

---

### `config.py` — The Settings Reader

**What it does:** Reads all environment variables and makes them available to the rest of the code as simple Python variables.

**When it runs:** Once, when the bot starts up. If a required variable is missing, it crashes immediately with a clear error message rather than failing silently later.

**What goes in:** Environment variables (set on Railway or in your `.env` file locally).

**What comes out:** Six clean variables: `TELEGRAM_BOT_TOKEN`, `ANTHROPIC_API_KEY`, `GOOGLE_SERVICE_ACCOUNT_JSON`, `GOOGLE_SERVICE_ACCOUNT_FILE`, `SUMMARY_HOUR`, `DEFAULT_CURRENCY`, `DEFAULT_TIMEZONE`.

**Real example:** You set `DEFAULT_CURRENCY=INR` in Railway. When the bot starts, `config.py` reads it and sets `DEFAULT_CURRENCY = "INR"`. Every other file that needs the currency just imports `from config import DEFAULT_CURRENCY` instead of reading the environment itself.

---

### `bot/handlers.py` — The Traffic Controller

**What it does:** Handles every plain text message that isn't a command. This is the heart of the bot — it orchestrates the full flow from "received message" to "sent reply".

**When it runs:** Every time a user sends a regular message (not a `/command`).

**What goes in:** The raw text message and the user's Telegram ID.

**What comes out:** A reply sent back to the user in Telegram.

**The five steps it runs:**
1. Look up the user in `data/users.json`. If they're not registered, ask them to do `/start`.
2. Send the message to Claude (via `ai/parser.py`) and get back structured data.
3. If Claude decided this isn't an expense (e.g. "how are you?"), send a polite redirect.
4. Write the expense to the user's Google Sheet (via `sheets/writer.py`).
5. Check if this expense pushes the user over their budget (via `bot/budget.py`).
6. Send the confirmation reply.

**Real example:** You send `biryani 180 lunch`. `handlers.py` gets it, calls Claude, gets back `{amount: 180, category: "Food", description: "Biryani", date: "2025-03-24"}`, writes it to your sheet, checks your Food budget, and replies "✅ Logged! Biryani · INR 180.00 · Food".

---

### `ai/parser.py` — The Brain

**What it does:** Sends your raw message to Claude and returns a structured Python dictionary with all the fields filled in.

**When it runs:** Every time `handlers.py` receives a message.

**What goes in:** Raw message text (e.g. `"kal petrol bhara 2000"`) and the user's timezone.

**What comes out:** A dictionary like:
```json
{
  "date": "2025-03-23",
  "description": "Petrol",
  "category": "Transport",
  "amount": 2000.0,
  "currency": "INR",
  "paid_by": "me",
  "split_with": [],
  "my_share": 2000.0,
  "is_expense": true,
  "uncertain": false
}
```

**How it works:**
1. Builds a system prompt that tells Claude: "You are an expense parser. Today is YYYY-MM-DD. Return ONLY valid JSON. Here are the rules..."
2. Sends your message to Claude Haiku (the fast, cheap Claude model)
3. Claude returns JSON text
4. `_extract_json()` parses it — with fallback handling in case Claude added extra text around the JSON
5. Returns the dictionary

**The `uncertain` flag:** If Claude isn't sure about something (e.g. you wrote `thing 500` with no category clue), it sets `uncertain: true` and still makes its best guess. The bot then adds a note to the reply: "I made some assumptions — reply /undo if wrong."

**Real example:** You send `kal petrol bhara 2000`. Claude understands "kal" = yesterday in Hindi, "petrol bhara" = filled petrol, "2000" = amount. It returns the JSON above with yesterday's date and Transport as the category.

---

### `models/expense.py` — The Blueprint

**What it does:** Defines what an "Expense" is — all its fields and their types. It's a data container, nothing more.

**When it runs:** Every time `handlers.py` creates an expense from Claude's output.

**What goes in:** The raw dictionary from Claude.

**What comes out:** A clean `Expense` object with typed fields.

**Why it exists:** Instead of passing a loose dictionary around the code, we convert it into an `Expense` object. This means if a field is missing or null, it gets a safe default instead of crashing. For example, if Claude forgets to include `currency`, it defaults to `"INR"` rather than crashing when we try to display it.

---

### `sheets/client.py` — The Google Sheets Connector

**What it does:** Handles authentication and connection to Google Sheets. One function: `get_worksheet(sheet_id)`.

**When it runs:** Every time any part of the code needs to talk to Google Sheets (logging, reading, undo, summary).

**What goes in:** A Google Sheet ID (the long string from the URL).

**What comes out:** A `worksheet` object you can read from and write to.

**The two auth modes:**
- **Railway/production:** Reads the full service account JSON from the `GOOGLE_SERVICE_ACCOUNT_JSON` environment variable. You paste the entire JSON as one long string into Railway's settings.
- **Local dev:** Reads from the `service_account.json` file on your computer.

**Auto-setup magic:** If the sheet doesn't have an "Expenses" tab yet, this function creates it automatically with the correct column headers. So users never need to set up their sheet beyond creating it and sharing it.

---

### `sheets/writer.py` — The Row Writer

**What it does:** Writes one expense as a row to Google Sheets, and handles `/undo` by deleting the last row.

**When it runs:** Every time a new expense is logged, or when the user sends `/undo`.

**What goes in:** A worksheet object and an `Expense` object.

**What comes out (for append):** The row number that was written (stored so `/undo` knows what to delete).

**The columns, in order:**
A: date | B: description | C: category | D: amount | E: currency | F: paid_by | G: split_with | H: my_share | I: raw_message | J: logged_at

**Real example:** You log `biryani 180 lunch`. Writer puts `["2025-03-24", "Biryani", "Food", 180.0, "INR", "me", "", 180.0, "biryani 180 lunch", "2025-03-24T12:30:00+05:30"]` into row 7 of your sheet.

---

### `sheets/reader.py` — The Row Reader

**What it does:** Two functions — one that totals spending in a category for a given month, another that returns a full monthly summary by category.

**When it runs:** After every expense (to check the budget), and when you request a summary.

**What goes in:** A worksheet, a category name (e.g. `"Food"`), and a month string (e.g. `"2025-03"`).

**What comes out:** A number (total spent) or a dictionary of `{category: total}`.

**Real example:** You've logged ₹3800 in Food this month and your budget is ₹5000. After you log a ₹500 biryani, reader totals it to ₹4300 (86%). Budget checker sees 86% > 80% and returns a warning string that gets appended to your confirmation reply.

---

### `bot/budget.py` — The Budget Checker

**What it does:** Compares current category spend against the user's budget limit and returns a warning string if they're over 80% or over 100%.

**When it runs:** After every expense is logged, as part of `handlers.py`.

**What goes in:** The worksheet, category, month, the user's budget dictionary, and currency.

**What comes out:** Either `None` (under budget) or a warning string ready to embed in the Telegram reply.

**The thresholds:**
- 80%–99% → ⚠️ "You've used X% of your Food budget this month (INR 4300 / 5000)"
- 100%+ → 🚨 "You've exceeded your Food budget this month (INR 5200 / 5000)"

---

### `bot/messages.py` — The Reply Formatter

**What it does:** Builds all the text strings that get sent back to users. None of the logic lives here — just formatting.

**When it runs:** Every time a reply needs to be sent.

**The key functions:**
- `confirmation_reply()` — the "✅ Logged!" message with all expense details
- `not_expense_reply()` — the message shown when Claude decides the input wasn't an expense
- `error_reply()` — shown when something unexpected crashes
- `daily_summary_message()` — the morning summary with colour-coded category bars

**The `escape_md()` function:** Telegram's message formatting system (called MarkdownV2) treats characters like `.`, `-`, `(`, `)` as special. If any user data contains these characters and we don't escape them, the message crashes. `escape_md()` runs on every dynamic value — amounts, descriptions, names — before they're inserted into a reply.

---

### `bot/commands.py` — The Slash Commands

**What it does:** Handles all the `/commands`: `/start`, `/setup`, `/undo`, `/summary`, `/budget`, `/help`.

**When it runs:** When a user sends a command.

**Command by command:**

- `/start` — If new user: explains how to connect their sheet. If existing user: reminds them how to log expenses.
- `/setup YOUR_SHEET_ID` — Registers the user and verifies the sheet is reachable before saving.
- `/undo` — Calls `sheets/writer.py`'s `delete_last_row()` to remove the last entry.
- `/summary` — Calls `sheets/reader.py` to get this month's totals, then formats and sends them.
- `/budget` — Shows the user their configured monthly limits per category.
- `/help` — Sends the example messages list.

---

### `data/registry.py` — The User Database

**What it does:** Reads and writes `data/users.json` — the file that remembers who is registered and what their settings are.

**When it runs:** On almost every message — to look up whether the user is registered, to save their sheet ID when they set up, and to remember the last row written (for `/undo`).

**What goes in / comes out:** A Telegram user ID (just a number). Returns their full settings dictionary or `None` if not found.

**What a user record looks like:**
```json
{
  "telegram_id": 123456789,
  "sheet_id": "1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgVE2upms",
  "timezone": "Asia/Kolkata",
  "currency": "INR",
  "budgets": {
    "Food": 5000,
    "Transport": 2000,
    "Entertainment": 3000,
    "Shopping": 4000,
    "Health": 2000,
    "Utilities": 1500,
    "Rent": 15000,
    "Other": 2000
  },
  "_last_row": 7
}
```

**Important note:** This file is committed to GitHub with a placeholder user. On Railway, the file is written to the server's disk at runtime whenever someone registers. This is fine for a single-user or small-scale bot. If you ever want to support hundreds of users, this would need to be replaced with a proper database.

---

### `scheduler/jobs.py` — The Morning Alarm

**What it does:** One function — `send_daily_summaries()` — that loops over every registered user and sends them their monthly summary.

**When it runs:** Automatically every day at `SUMMARY_HOUR` (default: 8am IST), triggered by the scheduler that `main.py` sets up on startup.

**What goes in:** The Telegram bot object (so it can send messages).

**What comes out:** A Telegram message sent to each registered user.

**Fault tolerance:** If one user's summary fails (e.g. their sheet was deleted), it logs the error and continues to the next user. One failure doesn't kill summaries for everyone.

---

### `data/users.json` — The User Records File

**What it does:** Stores all registered users and their settings. It's a plain text file in JSON format.

**When it changes:** When a new user runs `/setup`. The registry writes their entry to this file.

**The placeholder entry:** The file ships with a fake user (`123456789`) as an example. This is harmless — no real Telegram account has that ID by default.

---

### `railway.toml` — Railway's Instructions

**What it does:** Tells Railway how to build and run the project.

```toml
[build]
builder = "NIXPACKS"          # Auto-detect Python, install requirements.txt

[deploy]
startCommand = "python main.py"    # How to start the bot
restartPolicyType = "ON_FAILURE"   # Restart if it crashes
restartPolicyMaxRetries = 5        # But only up to 5 times
```

**When it's used:** Only by Railway's deployment system. Never runs locally.

---

## End-to-End Message Flow

Let's trace exactly what happens when you type `biryani 180 lunch` and hit send.

**1. You hit send in Telegram.**
Telegram's servers hold the message and wait for our bot to ask for it.

**2. `main.py` is polling.**
Every second or so, `python-telegram-bot` asks Telegram "any new messages?" Telegram says yes and delivers yours.

**3. `main.py` routes the message.**
It's not a `/command`, so it goes to the catch-all handler: `bot/handlers.py`'s `handle_message()`.

**4. `handlers.py` looks up the user.**
It reads `data/users.json` with your Telegram ID. Finds your record. Gets your `sheet_id`, `timezone`, `budgets`, `currency`.

**5. `handlers.py` calls `ai/parser.py`.**
`parse_expense("biryani 180 lunch", "Asia/Kolkata")` is called.

**6. `ai/parser.py` builds a prompt and calls Claude.**
It constructs a detailed system prompt including today's date and timezone. Then it calls Anthropic's API with your message as the user message. Claude Haiku processes it.

**7. Claude returns JSON.**
Something like:
```json
{"date":"2025-03-24","description":"Biryani","category":"Food","amount":180.0,"currency":"INR","paid_by":"me","split_with":[],"my_share":180.0,"is_expense":true,"uncertain":false}
```

**8. `ai/parser.py` parses and returns the dict.**
`_extract_json()` converts the text into a Python dictionary. Returned to `handlers.py`.

**9. `handlers.py` checks `is_expense`.**
It's `true`, so we continue.

**10. `models/expense.py` creates an `Expense` object.**
`Expense.from_dict(parsed)` converts the dictionary into a typed object with safe defaults.

**11. `sheets/client.py` connects to Google Sheets.**
`get_worksheet(your_sheet_id)` authenticates with your service account and returns the Expenses worksheet.

**12. `sheets/writer.py` appends the row.**
`append_expense(worksheet, expense)` writes the row to column A through J. Returns row number 7 (for example).

**13. `data/registry.py` saves the row number.**
`save_last_row(telegram_id, 7)` updates `users.json` so `/undo` knows to delete row 7.

**14. `sheets/reader.py` totals your Food spending.**
`get_category_total(worksheet, "Food", "2025-03")` reads all March rows and adds up `my_share` where category is Food.

**15. `bot/budget.py` checks the total.**
Food total is ₹3980. Budget is ₹5000. That's 79.6% — under the 80% warning threshold. Returns `None`.

**16. `bot/messages.py` builds the reply.**
`confirmation_reply(expense, warning=None, uncertain=False)` formats:
```
✅ Logged!
📝 Biryani
💰 INR 180.00 — Food
📅 2025-03-24
```

**17. The reply goes back to Telegram.**
`update.message.reply_text(reply)` sends it. Telegram delivers it to you.

Total time: roughly 1–2 seconds, almost all of which is the Claude API call.

---

## Common Problems and Fixes

### "Bot is not responding at all"

**Most likely cause:** The bot crashed on startup, usually due to a missing environment variable.

**How to diagnose:** Open Railway → your project → Deployments → click the latest deployment → View Logs. Look for a line like `Missing required environment variable: TELEGRAM_BOT_TOKEN`.

**Fix:** Add the missing variable in Railway → Variables tab → add it → redeploy.

---

### "Bot says 'You're not registered yet' even after /setup"

**Most likely cause:** The `/setup` command failed silently, or you sent the Sheet ID with extra spaces.

**How to diagnose:** Try `/setup YOUR_SHEET_ID` again and watch the reply carefully. If it says "Couldn't access that sheet", the issue is sheet permissions.

**Fix:** Make sure your Google Sheet is shared (Editor access) with the service account's `client_email`. Find that email inside your service account JSON — it looks like `something@project-name.iam.gserviceaccount.com`.

---

### "Bot logs expenses but the Google Sheet stays empty"

**Most likely cause:** The bot is writing to a different sheet than you're looking at, OR the `Expenses` tab wasn't created.

**How to diagnose:** Check Railway logs after sending a message — look for errors from `sheets/writer.py`. Also confirm in Google Sheets that a tab called `Expenses` exists (the bot creates it automatically on first write).

**Fix:** If the `Expenses` tab doesn't exist and the bot didn't create it, there's likely a permissions issue. Re-share the sheet with Editor access.

---

### "Claude keeps getting the category wrong"

**This is expected sometimes.** Claude makes its best guess. Categories available are: Food, Transport, Entertainment, Shopping, Health, Utilities, Rent, Other.

**What to do:** For ambiguous things, be slightly more specific. `medicine 500` → Claude guesses Health correctly. `thing 200` → Claude might guess Other.

**Future fix:** You could add a custom category mapping in the system prompt for terms specific to your spending habits.

---

### "Daily summaries aren't arriving"

**Most likely causes:**
1. `SUMMARY_HOUR` is set to a UTC time but you expected IST (IST is UTC+5:30)
2. The bot restarted at some point and the scheduler didn't survive

**How to diagnose:** Check Railway logs around 8am IST for lines saying "Daily summary sent to user..." or any error from `scheduler/jobs.py`.

**Fix for timezone:** Set `SUMMARY_HOUR=8` and `DEFAULT_TIMEZONE=Asia/Kolkata`. The scheduler uses the timezone when calculating when to fire, so 8 in IST means 8am IST.

**Fix for restarts:** Railway's `restartPolicyType = "ON_FAILURE"` handles crashes, but if you manually redeployed, the scheduler restarted fresh and will fire correctly at the next scheduled time.

---

### "Got a budget warning when I shouldn't have"

**Cause:** The budget limits are set in `data/users.json` per user. The defaults set at registration are: Food ₹5000, Transport ₹2000, etc.

**Fix:** Edit `data/users.json` directly and change the numbers. On Railway, you'd need to either edit it via Railway's shell or add a `/setbudget` command (a future feature). For now, the quickest path is editing the file locally and pushing to GitHub.

---

### "The bot replied with an error message"

**What happened:** Something unexpected crashed in `handlers.py`. The error is caught and a friendly message is shown instead of a raw Python traceback.

**How to diagnose:** Check Railway logs for a line saying `Error handling message from user ...` — the full stack trace will be there.

**Most common root cause:** A temporary Anthropic or Google API timeout. Usually resolves by sending the message again.
