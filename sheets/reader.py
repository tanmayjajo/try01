from typing import Dict

import gspread


def get_category_total(
    worksheet: gspread.Worksheet, category: str, month: str
) -> float:
    # Sum my_share for all rows matching the given category and month (YYYY-MM)
    rows = worksheet.get_all_records()
    total = 0.0
    for row in rows:
        row_date = str(row.get("date", ""))
        row_category = row.get("category", "")
        if row_date.startswith(month) and row_category == category:
            try:
                total += float(row.get("my_share", 0) or 0)
            except (ValueError, TypeError):
                pass
    return total


def get_monthly_summary(worksheet: gspread.Worksheet, month: str) -> Dict[str, float]:
    # Return a dict of category → total my_share for every row in the given month (YYYY-MM)
    rows = worksheet.get_all_records()
    summary: Dict[str, float] = {}
    for row in rows:
        if not str(row.get("date", "")).startswith(month):
            continue
        category = row.get("category") or "Other"
        try:
            amount = float(row.get("my_share", 0) or 0)
        except (ValueError, TypeError):
            amount = 0.0
        summary[category] = summary.get(category, 0.0) + amount
    return summary
