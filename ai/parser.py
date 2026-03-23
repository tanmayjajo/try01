import json
import re
from datetime import datetime

import anthropic
import pytz

from config import ANTHROPIC_API_KEY

# All valid expense categories — Claude must normalise to one of these
VALID_CATEGORIES = [
    "Food", "Transport", "Entertainment", "Shopping",
    "Health", "Utilities", "Rent", "Other",
]

# Singleton Anthropic client (key is validated at first API call, not at init)
_client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)


def _build_system_prompt(today: str, timezone: str, now_iso: str) -> str:
    # Build the instruction prompt injected with today's date so Claude can resolve relative dates
    categories = ", ".join(VALID_CATEGORIES)
    return f"""You are an expense parsing assistant. The user's current date is {today} and their timezone is {timezone}.

Your job is to extract expense information from messages written in any language or format — English, Hindi, slang, shortforms, mixed.

Return ONLY a valid JSON object. No explanation, no markdown, no extra text — just the raw JSON.

The JSON must have exactly these keys:
{{
  "date": "YYYY-MM-DD",
  "description": "clean, human-readable description",
  "category": "one of: {categories}",
  "amount": 0.0,
  "currency": "INR",
  "paid_by": "me or person name",
  "split_with": [],
  "my_share": 0.0,
  "raw_message": "exact original message",
  "logged_at": "{now_iso}",
  "is_expense": true,
  "uncertain": false
}}

Rules:
- If the message is NOT an expense (greeting, question, command, or anything else), return is_expense: false and null for date, description, category, amount, paid_by, split_with, my_share. Keep raw_message and logged_at.
- Resolve relative dates like "kal", "yesterday", "aaj", "parso", "last Friday", "Monday" relative to today ({today}).
- If no date is mentioned, use today: {today}.
- Normalise category to exactly one of: {categories}. Use your best judgement.
- If split equally with N people (including the sender), my_share = amount / N.
- If someone else paid and the sender owes their portion, my_share = their portion only.
- If no split is mentioned: split_with = [] and my_share = amount.
- If paid_by is not specified, assume "me".
- Default currency to INR unless another currency is clearly stated.
- logged_at must always be: {now_iso}
- If you are uncertain about any field, set uncertain: true and still make your best guess for that field.
"""


def _extract_json(text: str) -> dict:
    # Multi-step JSON extraction: handles code fences, prefix text, and partial responses
    # Step 1: try direct parse — the happy path when Claude follows instructions
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Step 2: strip markdown code fences (```json ... ```) and try again
    cleaned = re.sub(r"```(?:json)?\s*", "", text).strip().rstrip("`").strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    # Step 3: find the first complete {...} block in case Claude added explanatory prefix text
    match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            pass

    # Step 4: safe fallback — treat as non-expense rather than crashing the handler
    return {"is_expense": False, "raw_message": text[:200], "logged_at": ""}


def parse_expense(raw_message: str, user_timezone: str = "Asia/Kolkata") -> dict:
    # Send the raw user message to Claude and return a structured expense dict
    tz = pytz.timezone(user_timezone)
    now = datetime.now(tz)
    today = now.strftime("%Y-%m-%d")
    now_iso = now.isoformat()

    system_prompt = _build_system_prompt(today, user_timezone, now_iso)

    response = _client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1024,
        system=system_prompt,
        messages=[{"role": "user", "content": raw_message}],
    )

    raw_text = response.content[0].text.strip()
    parsed = _extract_json(raw_text)

    # Always preserve the original message regardless of what Claude returned
    parsed["raw_message"] = raw_message
    return parsed
