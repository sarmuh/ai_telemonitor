import os
import asyncio
from telethon import TelegramClient, events
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.core.config import settings
from app.core.logger import logger
from app.services.ai_service import analyze_post
from app.services.ocr_service import extract_text_from_image
from app.db.database import AsyncSessionLocal
from app.db.models import ProcessedPost, Channel, UserChannel, User
from app.utils.text_utils import split_markdown_message
from aiogram.exceptions import TelegramForbiddenError
from aiogram.enums import ParseMode

client = TelegramClient('monitor_session', settings.TELEGRAM_API_ID, settings.TELEGRAM_API_HASH)

async def get_approved_subscriptions(chat_username: str, chat_id: int) -> list:
    """Kanalga obuna bo'lgan barcha faol foydalanuvchilarni topish"""
    async with AsyncSessionLocal() as session:
        # Kanalni topish
        query = select(Channel).where(
            (Channel.identifier == f"@{chat_username}".lower() if chat_username else False) |
            (Channel.identifier == str(chat_id))
        ).options(
            selectinload(Channel.subscribers).selectinload(UserChannel.user)
        )
        result = await session.execute(query)
        channel = result.scalars().first()
        
        if not channel or not channel.is_active:
            return []
            
        # Faqat approved va active userlarni olish
        approved_subs = [
            sub for sub in channel.subscribers 
            if sub.status == "approved" and sub.user.is_active
        ]
        return approved_subs

async def is_duplicate_or_save(channel_identifier: str, message_id: int) -> bool:
    """Xabar avval ishlangan bo'lsa True, yo'qsa saqlaydi va False qaytaradi"""
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(ProcessedPost).where(
                ProcessedPost.channel_identifier == channel_identifier,
                ProcessedPost.message_id == message_id
            )
        )
        if result.scalars().first():
            return True
        
        session.add(ProcessedPost(channel_identifier=channel_identifier, message_id=message_id))
        await session.commit()
        return False

async def send_to_user(user_id: int, text: str):
    """Foydalanuvchiga xabarni bo'lib yuborish va blokni tekshirish"""
    from app.services.bot_service import bot # Circular importni oldini olish
    chunks = split_markdown_message(text, max_length=3800)
    
    for index, chunk in enumerate(chunks):
        send_text = f"_(Davomi...)_\n\n{chunk}" if index > 0 else chunk
        try:
            await bot.send_message(chat_id=user_id, text=send_text, parse_mode=ParseMode.MARKDOWN)
        except TelegramForbiddenError:
            logger.warning(f"Foydalanuvchi {user_id} botni bloklagan. Bazadan o'chirilmoqda...")
            async with AsyncSessionLocal() as session:
                user = await session.get(User, user_id)
                if user:
                    user.is_active = False
                    await session.commit()
            break # Qolgan qismlarini yuborishni to'xtatish
        except Exception as e:
            logger.error(f"Xabar yuborishda xato (User: {user_id}): {e}")
            try:
                await bot.send_message(chat_id=user_id, text=chunk, parse_mode=None)
            except:
                pass

@client.on(events.NewMessage())
async def new_message_handler(event):
    if not event.is_channel and not event.is_group:
        return

    chat = await event.get_chat()
    chat_username = getattr(chat, 'username', None)
    chat_id = event.chat_id
    channel_identifier = f"@{chat_username}" if chat_username else str(chat_id)

    # Obunachilarni olish
    subscriptions = await get_approved_subscriptions(chat_username, chat_id)
    if not subscriptions:
        return

    if await is_duplicate_or_save(channel_identifier, event.id):
        return

    logger.info(f"Yangi post aniqlandi: {chat.title or chat_id}")
    
    text = event.message.text or ""
    image_text = None

    # Rasmlarni yuklab olish qismi o'chirib qo'yildi (joy va tezlikni tejash maqsadida)
    # if event.message.photo:
    #     os.makedirs("downloads", exist_ok=True)
    #     path = await event.message.download_media(file="downloads/")
    #     image_text = await extract_text_from_image(path)

    if not text and not image_text:
        return

    # Sarlavha va linkni oldindan tayyorlaymiz (barcha foydalanuvchilar uchun bir xil)
    safe_title = str(chat.title).replace('*', '').replace('_', '') if chat.title else ''
    safe_identifier = channel_identifier.replace('_', '\\_') # prevent bolding in markdown
    
    if chat_username:
        message_link = f"https://t.me/{chat_username}/{event.id}"
    else:
        # Private channel ID usually starts with -100
        clean_chat_id = str(chat_id).replace('-100', '')
        message_link = f"https://t.me/c/{clean_chat_id}/{event.id}"

    from app.services.bot_service import bot

    # Postni hamma qiziqishlarga qarab analiz qilib tarqatish
    for sub in subscriptions:
        user = sub.user
        
        # 1. Tahlildan oldin foydalanuvchini ogohlantiramiz
        notification_msg = None
        try:
            notification_msg = await bot.send_message(
                chat_id=user.id, 
                text=f"🔔 <b>{channel_identifier}</b> kanaliga yangi xabar keldi. AI tahlil qilmoqda...",
                parse_mode=ParseMode.HTML
            )
        except:
            pass
        
        # 2. AI orqali tahlil qilish
        analyzed_result = await analyze_post(text, image_text, filter_prompt=sub.filter_prompt)
        
        # 3. Tahlil tugagach, vaqtinchalik xabarni o'chiramiz
        if notification_msg:
            try:
                await bot.delete_message(chat_id=user.id, message_id=notification_msg.message_id)
            except:
                pass
        
        if analyzed_result.strip() == "IGNORE_POST":
            continue # Foydalanuvchi filtriga mos kelmadi, xabar o'chib ketdi va hech nima bormaydi
            
        final_message = f"📢 *Manba:* {safe_title} ({safe_identifier})\n\n{analyzed_result}\n\n🔗 [Original postni ko'rish]({message_link})"
        await send_to_user(user.id, final_message)

async def start_client():
    await client.start()
    logger.info("📡 Telegram User Client (Eshituvchi) ishga tushdi...")
    await client.run_until_disconnected()