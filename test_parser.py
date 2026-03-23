"""
Standalone test for ai/parser.py

Usage:
    python test_parser.py

Requirements:
    - ANTHROPIC_API_KEY must be set to a real key in .env (not the placeholder)
    - All other env vars can remain as placeholders
"""

import sys
from dotenv import load_dotenv

load_dotenv()

# Validate the key is not a placeholder before making API calls
import os
if os.getenv("ANTHROPIC_API_KEY") in (None, "", "test_key"):
    print("❌ ANTHROPIC_API_KEY is not set or still uses the placeholder value.")
    print("   Edit .env and replace 'test_key' with your real Anthropic API key, then retry.")
    sys.exit(1)

from ai.parser import parse_expense

# 8 test cases covering all edge cases defined in the requirements
TEST_CASES = [
    ("biryani 180 lunch aaj",                                          "basic Hindi/English mix, today's date"),
    ("split 600 dinner with rohit and priya, rohit ne pay kiya",       "split with explicit payer"),
    ("auto 45",                                                        "minimal input, no category"),
    ("kal petrol 500",                                                 "relative date (kal = yesterday)"),
    ("hello bhai kya haal",                                            "NOT an expense — should return is_expense=false"),
    ("rent 12000",                                                     "large amount, should map to Rent"),
    ("movie ticket 250 with sanket",                                   "split but no payer specified"),
    ("1200 groceries",                                                 "amount-first format"),
]

TIMEZONE = "Asia/Kolkata"


def print_result(msg: str, label: str, result: dict) -> None:
    print(f"\n{'─' * 64}")
    print(f"  Input   : {msg}")
    print(f"  Label   : {label}")
    print(f"  Expense : {result.get('is_expense')}")
    if result.get("is_expense"):
        print(f"  Date    : {result.get('date')}")
        print(f"  Desc    : {result.get('description')}")
        print(f"  Category: {result.get('category')}")
        print(f"  Amount  : {result.get('amount')} {result.get('currency')}")
        print(f"  Paid by : {result.get('paid_by')}")
        print(f"  Split   : {result.get('split_with')}")
        print(f"  My share: {result.get('my_share')}")
    if result.get("uncertain"):
        print(f"  ⚠️  uncertain=True — Claude made assumptions")
    if not result.get("is_expense"):
        print(f"  ℹ️  is_expense=False")


def main() -> None:
    print("=" * 64)
    print("  AI Parser Test — ai/parser.py")
    print(f"  Timezone: {TIMEZONE}")
    print("=" * 64)

    flagged = []

    for msg, label in TEST_CASES:
        try:
            result = parse_expense(msg, TIMEZONE)
            print_result(msg, label, result)

            # Flag anything that looks wrong
            if result.get("uncertain"):
                flagged.append((msg, "uncertain=True"))

            if not result.get("is_expense") and "NOT an expense" not in label:
                flagged.append((msg, "unexpected is_expense=False"))

            if result.get("is_expense") and "NOT an expense" in label:
                flagged.append((msg, "is_expense=True but expected False"))

        except Exception as e:
            print(f"\n{'─' * 64}")
            print(f"  Input : {msg}")
            print(f"  ❌ EXCEPTION: {e}")
            flagged.append((msg, f"exception: {e}"))

    print(f"\n{'=' * 64}")
    print("  SUMMARY")
    print(f"{'=' * 64}")
    total = len(TEST_CASES)
    issues = len(flagged)

    if not flagged:
        print(f"  ✅ All {total} tests passed cleanly.")
    else:
        print(f"  ⚠️  {issues} item(s) need attention:")
        for msg, reason in flagged:
            print(f"    • \"{msg}\"")
            print(f"      → {reason}")
    print()


if __name__ == "__main__":
    main()
