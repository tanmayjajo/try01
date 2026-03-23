"""
Standalone test for sheets/writer.py and sheets/reader.py

Usage:
    1. Set SHEET_ID below to your real Google Sheet ID
    2. Make sure GOOGLE_SERVICE_ACCOUNT_JSON (or FILE) is set in .env
    3. Run: python test_sheets.py

The test appends one dummy expense row, reads it back, then deletes it.
It leaves your sheet in the same state it started in.
"""

import sys
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

# ← Replace with your actual Google Sheet ID before running
SHEET_ID = "1f4Pm6FdeVtPE3rmaJfNMceOl0gOynQ_tgP13YwF_1O4"

import os
if SHEET_ID == "YOUR_SHEET_ID_HERE":
    print("❌ Please set SHEET_ID at the top of test_sheets.py before running.")
    sys.exit(1)

# Validate credentials are not placeholder
raw_json = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON", "")
if raw_json in ("{}", ""):
    sa_file = os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE", "")
    if not sa_file or not os.path.exists(sa_file):
        print("❌ Google credentials are not configured.")
        print("   Set GOOGLE_SERVICE_ACCOUNT_JSON to your real service account JSON, or")
        print("   set GOOGLE_SERVICE_ACCOUNT_FILE to the path of your service_account.json file.")
        sys.exit(1)

from models.expense import Expense
from sheets.client import get_worksheet
from sheets.writer import append_expense, delete_last_row
from sheets.reader import get_category_total, get_monthly_summary

PASS = "✅"
FAIL = "❌"
WARN = "⚠️ "


def section(title: str) -> None:
    print(f"\n{'─' * 56}")
    print(f"  {title}")
    print(f"{'─' * 56}")


def main() -> None:
    print("=" * 56)
    print("  Google Sheets Integration Test")
    print("=" * 56)

    # ── Step 1: connect ──────────────────────────────────────
    section("Step 1 — Connect to sheet")
    try:
        ws = get_worksheet(SHEET_ID)
        print(f"{PASS} Connected: '{ws.spreadsheet.title}' → tab: '{ws.title}'")
    except Exception as e:
        print(f"{FAIL} Could not connect: {e}")
        sys.exit(1)

    # ── Step 2: count existing rows (to verify deletion later) ─
    initial_rows = len(ws.get_all_values())
    print(f"   Current row count (including header): {initial_rows}")

    # ── Step 3: build dummy expense ──────────────────────────
    now = datetime.now()
    month = now.strftime("%Y-%m")
    dummy = Expense(
        date=now.strftime("%Y-%m-%d"),
        description="Test Coffee (integration test)",
        category="Food",
        amount=80.0,
        currency="INR",
        paid_by="me",
        split_with=[],
        my_share=80.0,
        raw_message="test coffee 80",
        logged_at=now.isoformat(),
        is_expense=True,
        uncertain=False,
    )

    # ── Step 4: append ───────────────────────────────────────
    section("Step 2 — Append dummy expense row")
    try:
        row_num = append_expense(ws, dummy)
        print(f"{PASS} Appended at row {row_num}: '{dummy.description}' INR {dummy.amount}")
    except Exception as e:
        print(f"{FAIL} append_expense failed: {e}")
        sys.exit(1)

    # ── Step 5: read back with get_category_total ────────────
    section("Step 3 — Read back with get_category_total")
    try:
        total = get_category_total(ws, "Food", month)
        print(f"{PASS} Food total for {month}: INR {total:.2f}")
        if total < dummy.my_share:
            print(f"{WARN} Total ({total}) is less than the row we just added ({dummy.my_share}) — check for existing Food rows")
    except Exception as e:
        print(f"{FAIL} get_category_total failed: {e}")

    # ── Step 6: read back with get_monthly_summary ───────────
    section("Step 4 — Read back with get_monthly_summary")
    try:
        summary = get_monthly_summary(ws, month)
        print(f"{PASS} Monthly summary for {month}:")
        for cat, amt in sorted(summary.items()):
            print(f"       {cat}: INR {amt:.2f}")
        if "Food" not in summary:
            print(f"{WARN} 'Food' not found in summary — row may not have been read correctly")
    except Exception as e:
        print(f"{FAIL} get_monthly_summary failed: {e}")

    # ── Step 7: delete last row (/undo simulation) ────────────
    section("Step 5 — Delete last row (/undo simulation)")
    try:
        deleted = delete_last_row(ws)
        if deleted:
            print(f"{PASS} Last row deleted successfully")
        else:
            print(f"{WARN} delete_last_row returned False — sheet appears empty")
    except Exception as e:
        print(f"{FAIL} delete_last_row failed: {e}")
        sys.exit(1)

    # ── Step 8: verify row count is back to initial ───────────
    section("Step 6 — Verify deletion")
    try:
        final_rows = len(ws.get_all_values())
        if final_rows == initial_rows:
            print(f"{PASS} Row count is back to {final_rows} — sheet is clean")
        else:
            print(f"{WARN} Row count is {final_rows}, expected {initial_rows} — manual cleanup may be needed")

        total_after = get_category_total(ws, "Food", month)
        if total_after < total:
            print(f"{PASS} Food total dropped from {total:.2f} to {total_after:.2f} — row confirmed deleted")
        else:
            print(f"{WARN} Food total unchanged at {total_after:.2f} — row may not have been deleted")
    except Exception as e:
        print(f"{FAIL} Verification failed: {e}")

    print(f"\n{'=' * 56}")
    print("  Done.")
    print(f"{'=' * 56}\n")


if __name__ == "__main__":
    main()
