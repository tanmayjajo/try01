import logging
from datetime import datetime

import pytz
from telegram import Bot

from bot.messages import daily_summary_message
from config import DEFAULT_CURRENCY, DEFAULT_TIMEZONE
from data.registry import _load
from sheets.client import get_worksheet
from sheets.reader import get_monthly_summary

logger = logging.getLogger(__name__)


async def send_daily_summaries(bot: Bot) -> None:
    # Iterate over every registered user and send them their monthly summary via Telegram
    users = _load()

    for telegram_id, user in users.items():
        try:
            tz = pytz.timezone(user.get("timezone", DEFAULT_TIMEZONE))
            month = datetime.now(tz).strftime("%Y-%m")

            worksheet = get_worksheet(user["sheet_id"])
            summary = get_monthly_summary(worksheet, month)

            currency = user.get("currency", DEFAULT_CURRENCY)
            msg = daily_summary_message(
                summary, user.get("budgets", {}), month, currency
            )

            await bot.send_message(
                chat_id=int(telegram_id),
                text=msg,
                parse_mode="MarkdownV2",
            )
            logger.info(f"Daily summary sent to user {telegram_id}")
        except Exception as e:
            # Log per-user failures without aborting the rest of the loop
            logger.error(
                f"Failed to send daily summary to user {telegram_id}: {e}",
                exc_info=True,
            )
