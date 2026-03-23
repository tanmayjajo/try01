import logging

import pytz
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from telegram.ext import Application, ApplicationBuilder, CommandHandler, MessageHandler, filters

from bot.commands import cmd_budget, cmd_help, cmd_setup, cmd_start, cmd_summary, cmd_undo
from bot.handlers import handle_message
from config import DEFAULT_TIMEZONE, SUMMARY_HOUR, TELEGRAM_BOT_TOKEN
from scheduler.jobs import send_daily_summaries

logging.basicConfig(
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


async def on_startup(app: Application) -> None:
    # Start the APScheduler daily summary job once the bot's event loop is running
    scheduler = AsyncIOScheduler(timezone=pytz.timezone(DEFAULT_TIMEZONE))
    scheduler.add_job(
        send_daily_summaries,
        trigger="cron",
        hour=SUMMARY_HOUR,
        minute=0,
        kwargs={"bot": app.bot},
    )
    scheduler.start()
    app.bot_data["scheduler"] = scheduler
    logger.info(f"Scheduler started — daily summaries at {SUMMARY_HOUR}:00 {DEFAULT_TIMEZONE}")


async def on_shutdown(app: Application) -> None:
    # Cleanly stop the scheduler when the bot shuts down
    scheduler = app.bot_data.get("scheduler")
    if scheduler and scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped")


def main() -> None:
    # Build the application, register all handlers, and start polling
    app = (
        ApplicationBuilder()
        .token(TELEGRAM_BOT_TOKEN)
        .post_init(on_startup)
        .post_shutdown(on_shutdown)
        .build()
    )

    # Command handlers
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("setup", cmd_setup))
    app.add_handler(CommandHandler("undo", cmd_undo))
    app.add_handler(CommandHandler("summary", cmd_summary))
    app.add_handler(CommandHandler("budget", cmd_budget))
    app.add_handler(CommandHandler("help", cmd_help))

    # Catch-all text handler — processes every non-command message as a potential expense
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("Bot is running — press Ctrl+C to stop")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
