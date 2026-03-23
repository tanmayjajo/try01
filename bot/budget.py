from typing import Optional

import gspread

from sheets.reader import get_category_total


def check_budget(
    worksheet: gspread.Worksheet,
    category: str,
    month: str,
    budgets: dict,
    currency: str = "INR",
) -> Optional[str]:
    # Compare the current category spend to the user's budget; return a MarkdownV2-safe warning or None
    budget_limit = budgets.get(category)
    if not budget_limit:
        return None

    total = get_category_total(worksheet, category, month)
    pct = total / budget_limit

    # Parentheses are escaped (\( \)) so the string is safe to embed in a MarkdownV2 message
    if pct >= 1.0:
        return (
            f"🚨 You've exceeded your {category} budget this month "
            f"\\({currency} {total:.0f} / {budget_limit:.0f}\\)"
        )
    if pct >= 0.8:
        return (
            f"⚠️ You've used {pct * 100:.0f}% of your {category} budget this month "
            f"\\({currency} {total:.0f} / {budget_limit:.0f}\\)"
        )
    return None
