import asyncio
import os
import sys

# Ensure the root directory is in sys.path so 'app' module can be found
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.db.database import engine
from app.db.models import Base
from app.core.logger import logger
from app.services.bot_service import start_bot, bot
from app.services.user_client import start_client

async def init_db():
    """Ma'lumotlar bazasi jadvallarini yaratish"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("✅ Ma'lumotlar bazasi tayyor.")

async def main():
    logger.info("🚀 Tizim ishga tushirilmoqda...")
    
    # 1. Bazani tayyorlash
    await init_db()
    
    # 2. Botni orqa fonda (background task) ishga tushirish
    bot_task = asyncio.create_task(start_bot())
    
    try:
        # 3. Telethon klientini asosiy jarayonda ishga tushirish
        await start_client()
    except (KeyboardInterrupt, SystemExit):
        logger.info("🛑 Tizim to'xtatilmoqda...")
    finally:
        # Dastur to'xtaganda resurslarni tozalash
        bot_task.cancel()
        await bot.session.close()

if __name__ == "__main__":
    # Windows muhiti uchun asinxronlik xatolarini oldini olish
    if os.name == 'nt':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
        
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass