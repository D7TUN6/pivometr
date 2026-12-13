import asyncio
import logging
import os
import signal
import sys
from pathlib import Path

import aiosqlite
from telegram import BotCommand
from telegram.ext import Application, CallbackQueryHandler, MessageHandler, filters

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import db  # noqa: E402
from src.handlers import handle_callback, handle_message, set_bot_username

logger = logging.getLogger(__name__)


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    db_path = os.environ.get("DB_PATH", "pivometr.db")
    bot_api_url = os.environ.get("BOT_API_URL", "")

    async def post_init(application: Application):
        db_conn = await aiosqlite.connect(db_path)
        await db.init_schema(db_conn)
        application.bot_data["db"] = db_conn

        bot_info = await application.bot.get_me()
        bot_username = bot_info.username or ""
        set_bot_username(bot_username)
        logger.info("bot: @%s (id %s)", bot_username, bot_info.id)

        try:
            await application.bot.set_my_commands([
                BotCommand("start", "start"),
                BotCommand("help", "help"),
                BotCommand("top", "top drinkers"),
                BotCommand("drinks", "drinks list"),
                BotCommand("add", "add drink"),
                BotCommand("delete", "delete drink"),
                BotCommand("lang", "language"),
                BotCommand("force", "все боты пишут мяу"),
                BotCommand("stats", "статистика бота"),
            ])
        except Exception as exc:
            logger.warning("failed to set bot commands (non-fatal): %s", exc)

    async def post_shutdown(application: Application):
        db_conn = application.bot_data.get("db")
        if db_conn:
            await db_conn.close()

    builder = Application.builder()

    if bot_api_url:
        logger.info("using local bot api server: %s", bot_api_url)
        builder = builder.base_url(bot_api_url + "/bot")

    builder.token(os.environ.get("BOT_TOKEN", ""))
    builder.post_init(post_init)
    builder.post_shutdown(post_shutdown)

    app = builder.build()
    app.add_handler(MessageHandler(filters.TEXT | filters.COMMAND, handle_message))
    app.add_handler(CallbackQueryHandler(handle_callback))

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    def _signal_handler(sig, frame):
        logger.info("received signal %s, shutting down", sig)
        loop.call_soon_threadsafe(loop.stop)

    signal.signal(signal.SIGINT, _signal_handler)
    signal.signal(signal.SIGTERM, _signal_handler)

    logger.info("starting polling")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
