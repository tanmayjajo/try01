import logging
from datetime import datetime

import pytz
from telegram import Update
from telegram.ext import ContextTypes

from bot.messages import daily_summary_message
from config import DEFAULT_CURRENCY, DEFAULT_TIMEZONE
from data.registry import get_user, register_user
from sheets.client import get_worksheet
from sheets.reader import get_monthly_summary
from sheets.writer import delete_last_row

logger = logging.getLogger(__name__)


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    # Welcome a new user and explain how to connect their Google Sheet
    telegram_id = str(update.effective_user.id)
    user = get_user(telegram_id)

    if user:
        await update.message.reply_text(
            "You're already set up\\! Send me an expense like:\n"
            "`biryani 180 lunch`\n\n"
            "Use /help for more examples\\.",
            parse_mode="MarkdownV2",
        )
        return

    await update.message.reply_text(
        "👋 Welcome to your Expense Tracker\\!\n\n"
        "To get started I need your Google Sheet ID\\.\n\n"
        "*Steps:*\n"
        "1\\. Create a new Google Sheet\n"
        "2\\. Share it \\(Editor access\\) with the service account email in your setup\n"
        "3\\. Copy the Sheet ID from the URL — it's the long string between `/d/` and `/edit`\n"
        "4\\. Send me: `/setup YOUR_SHEET_ID`",
        parse_mode="MarkdownV2",
    )


async def cmd_setup(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    # Register the user with the sheet ID they provide and verify access immediately
    telegram_id = str(update.effective_user.id)

    if not context.args:
        await update.message.reply_text(
            "Usage: `/setup YOUR_GOOGLE_SHEET_ID`", parse_mode="MarkdownV2"
        )
        return

    sheet_id = context.args[0].strip()

    try:
        # Verify the sheet is reachable before saving — this will raise if not
        get_worksheet(sheet_id)
        register_user(telegram_id, sheet_id)
        await update.message.reply_text(
            "✅ All set\\! Your sheet is connected\\.\n\n"
            "Now send me any expense:\n"
            "• `chai 20`\n"
            "• `uber 180 office`\n"
            "• `split 600 dinner with aman, he paid`",
            parse_mode="MarkdownV2",
        )
    except Exception as e:
        logger.error(f"Setup failed for {telegram_id}: {e}", exc_info=True)
        await update.message.reply_text(
            "❌ Couldn't access that sheet\\. Make sure:\n"
            "1\\. The Sheet ID is correct\n"
            "2\\. The sheet is shared with the service account email \\(Editor access\\)",
            parse_mode="MarkdownV2",
        )


async def cmd_undo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    # Delete the last row written to the user's sheet
    telegram_id = str(update.effective_user.id)
    user = get_user(telegram_id)

    if not user:
        await update.message.reply_text("You're not registered yet\\. Use /start\\.", parse_mode="MarkdownV2")
        return

    try:
        worksheet = get_worksheet(user["sheet_id"])
        deleted = delete_last_row(worksheet)
        if deleted:
            await update.message.reply_text("↩️ Last expense deleted\\.", parse_mode="MarkdownV2")
        else:
            await update.message.reply_text("Nothing to undo — your sheet has no data rows\\.", parse_mode="MarkdownV2")
    except Exception as e:
        logger.error(f"Undo failed for {telegram_id}: {e}", exc_info=True)
        await update.message.reply_text("Couldn't undo — something went wrong\\.", parse_mode="MarkdownV2")


async def cmd_summary(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    # Send the current month's expense summary for the requesting user
    telegram_id = str(update.effective_user.id)
    user = get_user(telegram_id)

    if not user:
        await update.message.reply_text("You're not registered yet\\. Use /start\\.", parse_mode="MarkdownV2")
        return

    try:
        tz = pytz.timezone(user.get("timezone", DEFAULT_TIMEZONE))
        month = datetime.now(tz).strftime("%Y-%m")
        worksheet = get_worksheet(user["sheet_id"])
        summary = get_monthly_summary(worksheet, month)
        currency = user.get("currency", DEFAULT_CURRENCY)
        msg = daily_summary_message(summary, user.get("budgets", {}), month, currency)
        await update.message.reply_text(msg, parse_mode="MarkdownV2")
    except Exception as e:
        logger.error(f"Summary failed for {telegram_id}: {e}", exc_info=True)
        await update.message.reply_text("Couldn't generate summary — something went wrong\\.", parse_mode="MarkdownV2")


async def cmd_budget(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    # Show the user their configured monthly budget limits per category
    telegram_id = str(update.effective_user.id)
    user = get_user(telegram_id)

    if not user:
        await update.message.reply_text("You're not registered yet\\. Use /start\\.", parse_mode="MarkdownV2")
        return

    budgets = user.get("budgets", {})
    currency = user.get("currency", DEFAULT_CURRENCY)

    if not budgets:
        await update.message.reply_text(
            "No budgets set\\. Edit `data/users.json` to add limits per category\\.",
            parse_mode="MarkdownV2",
        )
        return

    lines = ["📋 *Your Monthly Budgets*\n"]
    for cat, amount in budgets.items():
        lines.append(f"• {cat}: {currency} {amount:,.0f}")

    await update.message.reply_text("\n".join(lines), parse_mode="MarkdownV2")


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    # Display usage examples and available commands
    msg = (
        "*Expense Tracker — Help*\n\n"
        "*Log an expense \\(just send a message\\):*\n"
        "• `biryani 180 lunch`\n"
        "• `auto 45`\n"
        "• `uber 650 yesterday`\n"
        "• `split 1200 dinner with priya and aman`\n"
        "• `rohit paid 800 groceries, split 4 ways`\n"
        "• `kal petrol bhara 2000`\n\n"
        "*Commands:*\n"
        "/summary — This month's category breakdown\n"
        "/budget — View your budget limits\n"
        "/undo — Delete the last logged expense\n"
        "/help — This message"
    )
    await update.message.reply_text(msg, parse_mode="MarkdownV2")
