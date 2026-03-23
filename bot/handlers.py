import logging

from telegram import Update
from telegram.ext import ContextTypes

from ai.parser import parse_expense
from bot.budget import check_budget
from bot.messages import confirmation_reply, error_reply, not_expense_reply
from config import DEFAULT_CURRENCY
from data.registry import get_user, save_last_row
from models.expense import Expense
from sheets.client import get_worksheet
from sheets.writer import append_expense

logger = logging.getLogger(__name__)


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    # Central handler: parse the message → write to sheet → check budget → reply
    raw_message = update.message.text
    telegram_id = str(update.effective_user.id)

    user = get_user(telegram_id)
    if not user:
        await update.message.reply_text(
            "You're not registered yet\\. Use /start to set up your expense tracker\\.",
            parse_mode="MarkdownV2",
        )
        return

    try:
        # Step 1 — ask Claude to parse the raw message into structured data
        parsed = parse_expense(raw_message, user.get("timezone", "Asia/Kolkata"))

        # Step 2 — if Claude decided this is not an expense, guide the user and stop
        if not parsed.get("is_expense"):
            await update.message.reply_text(not_expense_reply(), parse_mode="MarkdownV2")
            return

        expense = Expense.from_dict(parsed)

        # Step 3 — write the expense row to the user's Google Sheet
        worksheet = get_worksheet(user["sheet_id"])
        row_num = append_expense(worksheet, expense)

        # Persist the row number so /undo can target the correct row
        save_last_row(telegram_id, row_num)

        # Step 4 — check whether this expense pushes the user over a budget threshold
        month = expense.date[:7]  # YYYY-MM
        currency = user.get("currency", DEFAULT_CURRENCY)
        warning = check_budget(
            worksheet,
            expense.category,
            month,
            user.get("budgets", {}),
            currency,
        )

        # Step 5 — send the confirmation reply, including any budget alert
        reply = confirmation_reply(expense, warning, expense.uncertain)
        await update.message.reply_text(reply, parse_mode="MarkdownV2")

    except Exception as e:
        logger.error(
            f"Error handling message from user {telegram_id}: {e}", exc_info=True
        )
        # error_reply is also MarkdownV2 — it escapes the raw message internally
        await update.message.reply_text(error_reply(raw_message), parse_mode="MarkdownV2")
