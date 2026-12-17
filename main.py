from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from handlers.user import user_router
from handlers.schedule import schedule_router
from handlers.settings import settings_router
from utils.db import init_db

import asyncio
import logging
import sys
import os

TOKEN = os.environ.get("TOKEN")

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

dp.include_router(user_router)
dp.include_router(schedule_router)
dp.include_router(settings_router)


async def main() -> None:
    await init_db()
    logging.info("Connected to MongoDB successfully and verified indexes.")
    await dp.start_polling(bot)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, stream=sys.stdout)
    asyncio.run(main())
