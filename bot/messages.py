import re
from typing import Dict, Optional

from models.expense import Expense


def escape_md(text: str) -> str:
    # Escape all MarkdownV2 special characters so dynamic content never breaks Telegram's parser
    return re.sub(r'([_*\[\]()~`>#+=|{}.!\\-])', r'\\\1', str(text))


def confirmation_reply(
    expense: Expense,
    budget_warning: Optional[str] = None,
    uncertain: bool = False,
) -> str:
    # Build the success confirmation message; all dynamic fields are escaped for MarkdownV2
    split_info = ""
    if expense.split_with:
        names = ", ".join(escape_md(n) for n in expense.split_with)
        split_info = (
            f"\n👥 Split with: {names} "
            f"\\| Your share: {escape_md(expense.currency)} {escape_md(f'{expense.my_share:.2f}')}"
        )

    paid_info = ""
    if expense.paid_by and expense.paid_by.lower() != "me":
        paid_info = f"\n💳 Paid by: {escape_md(expense.paid_by)}"

    msg = (
        f"✅ Logged\\!\n"
        f"📝 {escape_md(expense.description)}\n"
        f"💰 {escape_md(expense.currency)} {escape_md(f'{expense.amount:.2f}')} — {escape_md(expense.category)}\n"
        f"📅 {escape_md(expense.date)}"
        f"{paid_info}"
        f"{split_info}"
    )

    if uncertain:
        msg += "\n\n_\\(I made some assumptions — reply /undo if wrong\\)_"

    if budget_warning:
        msg += f"\n\n{budget_warning}"

    return msg


def not_expense_reply() -> str:
    # Explain that the message was not recognised as an expense; backtick examples render as inline code
    return (
        "I couldn't detect an expense in your message\\.\n\n"
        "Try formats like:\n"
        "• `biryani 180 lunch`\n"
        "• `auto 45`\n"
        "• `split 600 dinner with rohit and priya, rohit paid`\n"
        "• `petrol 2000 yesterday`\n"
        "• `kal uber 320 office`\n\n"
        "Use /help for more examples\\."
    )


def error_reply(raw_message: str) -> str:
    # Reply when an unexpected error occurs; raw_message is escaped so it never breaks MarkdownV2
    return (
        "Something went wrong, please try again\\.\n"
        f"Your message was: _{escape_md(raw_message)}_"
    )


def daily_summary_message(
    summary: Dict[str, float],
    budgets: dict,
    month: str,
    currency: str = "INR",
) -> str:
    # Format the morning summary: one line per category with a colour-coded progress bar
    if not summary:
        return f"📊 No expenses logged in {escape_md(month)} yet\\. Start tracking today\\!"

    lines = [f"📊 *Expense Summary — {escape_md(month)}*\n"]
    total_spent = 0.0
    total_budget = sum(budgets.values()) if budgets else 0

    for category, spent in sorted(summary.items()):
        budget = budgets.get(category, 0)
        total_spent += spent
        if budget:
            pct = spent / budget * 100
            bar = "🟩" if pct < 80 else ("🟨" if pct < 100 else "🟥")
            lines.append(
                f"{bar} {category}: {currency} {spent:.0f} / {budget:.0f} \\({pct:.0f}%\\)"
            )
        else:
            lines.append(f"📌 {category}: {currency} {spent:.0f}")

    lines.append(f"\n💸 Total spent: {currency} {total_spent:.0f}")
    if total_budget:
        remaining = total_budget - total_spent
        lines.append(f"🏦 Total remaining: {currency} {remaining:.0f}")

    return "\n".join(lines)
