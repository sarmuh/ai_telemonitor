from aiogram import Bot, Dispatcher, Router, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from app.core.config import settings
from app.core.logger import logger
from app.db.database import AsyncSessionLocal
from app.db.models import User, Channel, UserChannel, ProcessedPost
from app.utils.text_utils import split_html_message, normalize_channel_name
from aiogram.exceptions import TelegramBadRequest

bot = Bot(token=settings.TELEGRAM_BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()
router = Router()

class UserState(StatesGroup):
    waiting_for_channel = State()
    waiting_for_filter = State()

class AdminState(StatesGroup):
    waiting_for_broadcast = State()
    waiting_for_admin_id = State()

def get_user_keyboard(is_admin: bool):
    # Tugmalarni ikki qator (yonma-yon) qilib joylashtiramiz
    keyboard = [
        [
            InlineKeyboardButton(text="➕ Kanal qo'shish", callback_data="req_channel"),
            InlineKeyboardButton(text="➖ O'chirish", callback_data="remove_channel")
        ],
        [
            InlineKeyboardButton(text="📋 Mening kanallarim", callback_data="my_channels"),
            InlineKeyboardButton(text="⚙️ Tungi rejim", callback_data="toggle_night")
        ]
    ]
    if is_admin:
        keyboard.append([
            InlineKeyboardButton(text="📊 Statistika", callback_data="admin_stats"),
            InlineKeyboardButton(text="📢 Xabar yuborish", callback_data="admin_broadcast")
        ])
        keyboard.append([
            InlineKeyboardButton(text="🌐 Barcha kanallar", callback_data="admin_channels"),
            InlineKeyboardButton(text="🗑 Global o'chirish", callback_data="admin_force_remove")
        ])
        keyboard.append([
            InlineKeyboardButton(text="🤖 Modelni o'zgartirish", callback_data="admin_change_model"),
            InlineKeyboardButton(text="👑 Admin qo'shish", callback_data="admin_add_admin")
        ])
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def get_cancel_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel_action")]]
    )

async def check_or_create_user(user_id: int, full_name: str) -> User:
    async with AsyncSessionLocal() as session:
        user = await session.get(User, user_id)
        if not user:
            is_admin = (user_id == settings.ADMIN_USER_ID)
            user = User(id=user_id, full_name=full_name, is_admin=is_admin, is_active=True)
            session.add(user)
            await session.commit()
            await session.refresh(user)
        else:
            changed = False
            if not user.is_active:
                user.is_active = True
                changed = True
            # Super admin doim admin bo'lib qoladi
            if user_id == settings.ADMIN_USER_ID and not user.is_admin:
                user.is_admin = True
                changed = True
            if changed:
                await session.commit()
                await session.refresh(user)
        return user

async def is_user_admin(user_id: int) -> bool:
    if user_id == settings.ADMIN_USER_ID:
        return True
    async with AsyncSessionLocal() as session:
        user = await session.get(User, user_id)
        return user.is_admin if user else False

@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()

    first_name = message.from_user.first_name or ""
    last_name = message.from_user.last_name or ""
    full_name = f"{first_name} {last_name}".strip()

    user = await check_or_create_user(message.from_user.id, full_name)

    text = f"👋 <b>Assalomu alaykum, {full_name}!</b>\nAI Kanal Tahlilchi tizimiga xush kelibsiz."
    await message.answer(text, reply_markup=get_user_keyboard(user.is_admin))

@router.message(Command("help"))
async def cmd_help(message: Message):
    help_text = (
        "🤖 <b>AI Kanal Tahlilchi Bot</b>\n\n"
        "Bu bot orqali siz o'zingizga qiziq bo'lgan Telegram kanallarini kuzatib borishingiz mumkin. "
        "Yangi post chiqqan zahoti Sun'iy Intellekt uni tahlil qilib, faqat sizga kerakli mavzulardagini o'zbek tiliga o'girib yuboradi.\n\n"
        "<b>Qanday foydalaniladi?</b>\n"
        "1. <b>Kanal qo'shish:</b> Menyu orqali o'zingiz xohlagan kanal nomini (masalan: <i>@channel_username</i>) yuboring.\n"
        "2. <b>Filtr qo'yish:</b> Kanalni qo'shayotganda qanday mavzudagi xabarlar kerakligini yozing (masalan: <i>faqat sport</i>).\n"
        "3. <b>Kutish:</b> Admin sizning so'rovingizni tasdiqlagach, kanaldagi xabarlar kela boshlaydi.\n\n"
        "<i>Tugmalardan foydalanib o'z kanallaringizni boshqarishingiz mumkin.</i>"
    )
    await message.answer(help_text)

@router.callback_query(F.data == "cancel_action")
async def cancel_action(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    is_admin = await is_user_admin(callback.from_user.id)
    try:
        await callback.message.edit_text("🚫 Harakat bekor qilindi.", reply_markup=get_user_keyboard(is_admin))
    except TelegramBadRequest:
        pass
    await callback.answer()

@router.callback_query(F.data == "toggle_night")
async def toggle_night(callback: CallbackQuery):
    async with AsyncSessionLocal() as session:
        user = await session.get(User, callback.from_user.id)
        user.night_mode = not user.night_mode
        status = "YOQILDI" if user.night_mode else "O'CHIRILDI"
        is_admin = user.is_admin
        await session.commit()
    try:
        await callback.message.edit_text(f"⚙️ Tungi rejim <b>{status}</b>.\n\n(Hozircha tungi xabarlarni ertalabga qoldirish logikasi to'liq yozilmagan, lekin sozlama saqlandi)", reply_markup=get_user_keyboard(is_admin))
    except TelegramBadRequest:
        pass
    await callback.answer()

@router.callback_query(F.data == "my_channels")
async def my_channels(callback: CallbackQuery):
    is_admin = await is_user_admin(callback.from_user.id)
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(UserChannel).where(UserChannel.user_id == callback.from_user.id).options(selectinload(UserChannel.channel))
        )
        subs = result.scalars().all()
        
        if not subs:
            text = "📭 Sizda hozircha hech qanday kanal yo'q."
        else:
            text = "📋 <b>Sizning kanallaringiz:</b>\n\n"
            for sub in subs:
                status_emoji = "✅" if sub.status == "approved" else ("⏳" if sub.status == "pending" else "❌")
                text += f"{status_emoji} {sub.channel.identifier} - Filtr: {sub.filter_prompt or 'Yoq'}\n"
    
    try:
        await callback.message.edit_text(text, reply_markup=get_user_keyboard(is_admin))
    except TelegramBadRequest:
        pass
    await callback.answer()

@router.callback_query(F.data == "remove_channel")
async def remove_channel_start(callback: CallbackQuery):
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(UserChannel).where(UserChannel.user_id == callback.from_user.id).options(selectinload(UserChannel.channel))
        )
        subs = result.scalars().all()
        
    if not subs:
        await callback.answer("Sizda o'chirish uchun kanallar yo'q.", show_alert=True)
        return
        
    keyboard = []
    for sub in subs:
        status_emoji = "✅" if sub.status == "approved" else ("⏳" if sub.status == "pending" else "❌")
        keyboard.append([InlineKeyboardButton(text=f"{status_emoji} {sub.channel.identifier}", callback_data=f"del_sub_{sub.id}")])
        
    keyboard.append([InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel_action")])
    
    try:
        await callback.message.edit_text("➖ <b>Qaysi kanalni kuzatishni to'xtatmoqchisiz?</b>\nIltimos, tanlang:", reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard))
    except TelegramBadRequest:
        pass
    await callback.answer()

@router.callback_query(F.data.startswith("del_sub_"))
async def process_del_sub(callback: CallbackQuery):
    sub_id = int(callback.data.split("_")[2])
    is_admin = await is_user_admin(callback.from_user.id)
    async with AsyncSessionLocal() as session:
        sub = await session.get(UserChannel, sub_id)
        if not sub or sub.user_id != callback.from_user.id:
            await callback.answer("Xatolik yoki bu kanal sizga tegishli emas.", show_alert=True)
            return
            
        channel = await session.get(Channel, sub.channel_id)
        channel_identifier = channel.identifier
        channel_id = channel.id
        
        await session.delete(sub)
        await session.commit()
        
        res = await session.execute(select(UserChannel).where(UserChannel.channel_id == channel_id, UserChannel.status == "approved"))
        active_subs = res.scalars().all()
        
        if not active_subs and callback.from_user.id != settings.ADMIN_USER_ID:
            try:
                await bot.send_message(settings.ADMIN_USER_ID, f"🗑 <b>{channel_identifier}</b> kanalini boshqa hech kim kuzatmayapti. Telethon akkauntingizdan chiqib ketishingiz (Leave channel) tavsiya etiladi.")
            except:
                pass
                
    try:
        await callback.message.edit_text(f"🗑 <b>{channel_identifier}</b> kanali ro'yxatingizdan o'chirildi.", reply_markup=get_user_keyboard(is_admin))
    except TelegramBadRequest:
        pass
    await callback.answer()

@router.callback_query(F.data == "req_channel")
async def req_channel(callback: CallbackQuery, state: FSMContext):
    is_admin = await is_user_admin(callback.from_user.id)
    async with AsyncSessionLocal() as session:
        user = await session.get(User, callback.from_user.id)
        result = await session.execute(select(UserChannel).where(UserChannel.user_id == user.id))
        subs_count = len(result.scalars().all())
        
        if subs_count >= user.max_channels and not is_admin:
            await callback.answer(f"⚠️ Sizda limit tugagan! Maksimal kanal: {user.max_channels}", show_alert=True)
            return

    await callback.message.edit_text(
        "➕ <b>Qo'shmoqchi bo'lgan kanal nomini yuboring.</b>\nMasalan: <code>https://t.me/username</code> yoki <code>@channel_name</code>",
        reply_markup=get_cancel_keyboard()
    )
    await state.set_state(UserState.waiting_for_channel)
    await callback.answer()

@router.message(UserState.waiting_for_channel)
async def process_channel(message: Message, state: FSMContext):
    # Kanal nomini standartlashtirish
    channel_name = normalize_channel_name(message.text)
    await state.update_data(channel=channel_name)
    
    await message.answer(
        f"🔍 <b>Kanal:</b> {channel_name}\n<b>AI qanday xabarlarni tarjima qilsin?</b>\nFiltr kiriting. Masalan: <i>Faqat texnologiya va sun'iy idrok haqida</i>\nAgar hamma xabarni xohlasangiz, <b>Hammasi</b> deb yozing.",
        reply_markup=get_cancel_keyboard()
    )
    await state.set_state(UserState.waiting_for_filter)

@router.message(UserState.waiting_for_filter)
async def process_filter(message: Message, state: FSMContext):
    filter_text = message.text.strip()
    if filter_text.lower() == "hammasi":
        filter_text = None
        
    data = await state.get_data()
    channel_identifier = data['channel']
    user_id = message.from_user.id
    is_admin = await is_user_admin(user_id)

    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Channel).where(Channel.identifier == channel_identifier))
        channel = result.scalars().first()
        
        is_already_active = False
        if not channel:
            channel = Channel(identifier=channel_identifier)
            session.add(channel)
            await session.flush()
        elif channel.is_active:
            is_already_active = True

        res_sub = await session.execute(
            select(UserChannel).where(UserChannel.user_id == user_id, UserChannel.channel_id == channel.id)
        )
        existing_sub = res_sub.scalars().first()

        if existing_sub:
            await message.answer("⚠️ Bu kanalga allaqachon so'rov yuborgansiz yoki obunasiz.", reply_markup=get_user_keyboard(is_admin))
            await state.clear()
            return
            
        status = "pending"
        if is_already_active or is_admin:
            status = "approved"

        sub = UserChannel(user_id=user_id, channel_id=channel.id, status=status, filter_prompt=filter_text)
        session.add(sub)
        await session.commit()
        
        if status == "approved":
            await message.answer(f"✅ Kanal avtomatik tasdiqlandi: {channel_identifier}", reply_markup=get_user_keyboard(is_admin))
            if user_id != settings.ADMIN_USER_ID:
                await bot.send_message(settings.ADMIN_USER_ID, f"ℹ️ <b>Yangi avto-obuna</b>\nUser: {message.from_user.full_name}\nKanal: {channel_identifier}")
        else:
            await message.answer("⏳ So'rovingiz adminga yuborildi. Tasdiqlanishini kuting.", reply_markup=get_user_keyboard(is_admin))
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="✅ Men obuna bo'ldim, ruxsat", callback_data=f"approve_{sub.id}")],
                [InlineKeyboardButton(text="❌ Rad etish", callback_data=f"reject_{sub.id}")]
            ])
            admin_msg = f"👤 <b>Yangi So'rov!</b>\nFoydalanuvchi: {message.from_user.full_name} ({user_id})\nKanal: <b>{channel_identifier}</b>\nFiltr: <i>{filter_text or 'Yoq'}</i>\n\n⚠️ <b>DIQQAT:</b> Ruxsat berishdan oldin Telethon akkauntingizdan (telefoningizdan) bu kanalga obuna bo'ling!"
            await bot.send_message(settings.ADMIN_USER_ID, admin_msg, reply_markup=keyboard)

    await state.clear()

@router.callback_query(F.data.startswith("approve_"))
async def admin_approve(callback: CallbackQuery):
    if not await is_user_admin(callback.from_user.id):
        await callback.answer("Sizga ruxsat yo'q!", show_alert=True)
        return
        
    sub_id = int(callback.data.split("_")[1])
    async with AsyncSessionLocal() as session:
        sub = await session.get(UserChannel, sub_id)
        if sub and sub.status == "pending":
            sub.status = "approved"
            channel = await session.get(Channel, sub.channel_id)
            channel.is_active = True
            await session.commit()
            
            await callback.message.edit_text(callback.message.text + "\n\n✅ <b>Tasdiqlandi!</b>")
            try:
                await bot.send_message(sub.user_id, f"🎉 <b>Tabriklaymiz!</b> Admin sizning <b>{channel.identifier}</b> kanaliga bo'lgan so'rovingizni tasdiqladi!")
            except:
                pass
        else:
            await callback.answer("Bu so'rov allaqachon ko'rib chiqilgan.", show_alert=True)

@router.callback_query(F.data.startswith("reject_"))
async def admin_reject(callback: CallbackQuery):
    if not await is_user_admin(callback.from_user.id):
        await callback.answer("Sizga ruxsat yo'q!", show_alert=True)
        return
        
    sub_id = int(callback.data.split("_")[1])
    async with AsyncSessionLocal() as session:
        sub = await session.get(UserChannel, sub_id)
        if sub and sub.status == "pending":
            channel = await session.get(Channel, sub.channel_id)
            channel_identifier = channel.identifier
            sub_user_id = sub.user_id
            
            # So'rovni bazadan butunlay o'chiramiz
            await session.delete(sub)
            await session.commit()
            
            # Boshqa obunachilar (pending yoki approved) bor-yo'qligini tekshiramiz
            res = await session.execute(select(UserChannel).where(UserChannel.channel_id == channel.id))
            other_subs = res.scalars().all()
            
            await callback.message.edit_text(callback.message.text + "\n\n❌ <b>Rad etildi!</b>")
            try:
                await bot.send_message(sub_user_id, f"😔 <b>Kechirasiz</b>, admin sizning <b>{channel_identifier}</b> kanaliga so'rovingizni rad etdi.")
            except:
                pass
                
            if not other_subs:
                # Agar hech kimda qolmagan bo'lsa, kanalni ham bazadan o'chiramiz
                await session.delete(channel)
                await session.commit()
                await bot.send_message(settings.ADMIN_USER_ID, f"🗑 <b>{channel_identifier}</b> kanalini boshqa hech kim kuzatmayapti. Kanal bazadan butunlay o'chirildi. Eslatma: Telethon akkauntingizdan ham chiqib ketishingiz (Leave channel) tavsiya etiladi.")
        else:
            await callback.answer("Bu so'rov allaqachon ko'rib chiqilgan yoki mavjud emas.", show_alert=True)

# ----------------- ADMIN PANEL QO'SHIMCHALARI -----------------

@router.callback_query(F.data == "admin_stats")
async def admin_stats(callback: CallbackQuery):
    if not await is_user_admin(callback.from_user.id):
        await callback.answer("Sizga ruxsat yo'q!", show_alert=True)
        return
        
    async with AsyncSessionLocal() as session:
        users_count = await session.scalar(select(func.count(User.id)))
        active_users = await session.scalar(select(func.count(User.id)).where(User.is_active == True))
        channels_count = await session.scalar(select(func.count(Channel.id)))
        processed_count = await session.scalar(select(func.count(ProcessedPost.id)))
        subs_count = await session.scalar(select(func.count(UserChannel.id)).where(UserChannel.status == 'approved'))
        
    stats_text = (
        "📊 <b>Tizim Statistikasi:</b>\n\n"
        f"👥 Barcha foydalanuvchilar: <b>{users_count}</b>\n"
        f"🟢 Faol foydalanuvchilar: <b>{active_users}</b>\n"
        f"📢 Bazadagi kanallar: <b>{channels_count}</b>\n"
        f"✅ Tasdiqlangan obunalar: <b>{subs_count}</b>\n"
        f"🔄 Qayta ishlangan postlar: <b>{processed_count}</b>"
    )
    
    try:
        await callback.message.edit_text(stats_text, reply_markup=get_user_keyboard(True))
    except TelegramBadRequest:
        pass
    await callback.answer()

@router.callback_query(F.data == "admin_channels")
async def admin_channels(callback: CallbackQuery):
    if not await is_user_admin(callback.from_user.id):
        await callback.answer("Sizga ruxsat yo'q!", show_alert=True)
        return
        
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Channel).options(selectinload(Channel.subscribers))
        )
        channels = result.scalars().all()
        
    if not channels:
        text = "📭 Bazada hech qanday kanal yo'q."
    else:
        text = "🌐 <b>Barcha Kanallar Ro'yxati:</b>\n\n"
        for ch in channels:
            # Faqat tasdiqlangan obunachilarni sanaymiz
            approved_count = sum(1 for sub in ch.subscribers if sub.status == 'approved')
            status = "🟢 Faol" if ch.is_active else "🔴 Nofaol"
            text += f"🔹 {ch.identifier} - 👥 {approved_count} ta obunachi | {status}\n"
            
    try:
        await callback.message.edit_text(text, reply_markup=get_user_keyboard(True))
    except TelegramBadRequest:
        pass
    await callback.answer()

@router.callback_query(F.data == "admin_force_remove")
async def admin_force_remove_start(callback: CallbackQuery):
    if not await is_user_admin(callback.from_user.id):
        await callback.answer("Sizga ruxsat yo'q!", show_alert=True)
        return
        
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Channel))
        channels = result.scalars().all()
        
    if not channels:
        await callback.answer("Bazada o'chirish uchun kanallar yo'q.", show_alert=True)
        return
        
    keyboard = []
    for ch in channels:
        keyboard.append([InlineKeyboardButton(text=f"🗑 {ch.identifier}", callback_data=f"adm_force_del_{ch.id}")])
        
    keyboard.append([InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel_action")])
    
    try:
        await callback.message.edit_text("⚠️ <b>Qaysi kanalni butunlay o'chirib tashlamoqchisiz?</b>\n(Barcha obunachilarga xabar ketadi)", reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard))
    except TelegramBadRequest:
        pass
    await callback.answer()

@router.callback_query(F.data.startswith("adm_force_del_"))
async def process_admin_force_del(callback: CallbackQuery):
    if not await is_user_admin(callback.from_user.id):
        return
        
    ch_id = int(callback.data.split("_")[3])
    async with AsyncSessionLocal() as session:
        channel = await session.get(Channel, ch_id)
        if not channel:
            await callback.answer("Kanal topilmadi.", show_alert=True)
            return
            
        channel_identifier = channel.identifier
        
        # Obunachilarni olish
        res = await session.execute(
            select(UserChannel).where(UserChannel.channel_id == channel.id).options(selectinload(UserChannel.user))
        )
        subs = res.scalars().all()
        
        # Ularni ogohlantirish
        for sub in subs:
            if sub.user.is_active and sub.user_id != settings.ADMIN_USER_ID:
                try:
                    await bot.send_message(sub.user_id, f"⚠️ <b>Diqqat!</b>\nAdmin <b>{channel_identifier}</b> kanalini monitoring tizimidan o'chirib tashladi. Siz endi bu kanaldan xabar olmaysiz.")
                except:
                    pass
                    
        # Kanalni butunlay o'chirish
        await session.delete(channel)
        await session.commit()
        
    try:
        await callback.message.edit_text(f"✅ <b>{channel_identifier}</b> tizimdan to'liq o'chirildi va barcha foydalanuvchilar ogohlantirildi.\n\nEslatma: Telethon akkauntingizdan ham bu kanaldan chiqib ketishni (Leave) unutmang!", reply_markup=get_user_keyboard(True))
    except TelegramBadRequest:
        pass
    await callback.answer()

@router.callback_query(F.data == "admin_change_model")
async def admin_change_model(callback: CallbackQuery):
    if not await is_user_admin(callback.from_user.id):
        return
        
    keyboard = [
        [InlineKeyboardButton(text="🔹 Gemini Modellar", callback_data="provider_gemini")],
        [InlineKeyboardButton(text="🔸 Groq Modellar", callback_data="provider_groq")],
        [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel_action")]
    ]
    try:
        await callback.message.edit_text("🤖 <b>Qaysi provayderning modellarini ko'rmoqchisiz?</b>", reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard))
    except TelegramBadRequest:
        pass
    await callback.answer()

@router.callback_query(F.data == "provider_gemini")
async def provider_gemini_models(callback: CallbackQuery):
    if not await is_user_admin(callback.from_user.id):
        return
        
    models = ["gemini-2.5-flash", "gemini-3.1-flash-lite-preview", "gemini-3.1-flash-lite"]
    keyboard = []
    for m in models:
        keyboard.append([InlineKeyboardButton(text=m, callback_data=f"set_model_gemini:{m}")])
    keyboard.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="admin_change_model")])
    
    try:
        await callback.message.edit_text("🔹 <b>Gemini Modellaridan birini tanlang:</b>", reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard))
    except TelegramBadRequest:
        pass
    await callback.answer()

@router.callback_query(F.data == "provider_groq")
async def provider_groq_models(callback: CallbackQuery):
    if not await is_user_admin(callback.from_user.id):
        return
        
    models = ["llama-3.3-70b-versatile", "openai/gpt-oss-120b", "qwen/qwen3-32b"]
    keyboard = []
    for m in models:
        keyboard.append([InlineKeyboardButton(text=m, callback_data=f"set_model_groq:{m}")])
    keyboard.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="admin_change_model")])
    
    try:
        await callback.message.edit_text("🔸 <b>Groq Modellaridan birini tanlang:</b>", reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard))
    except TelegramBadRequest:
        pass
    await callback.answer()

@router.callback_query(F.data.startswith("set_model_"))
async def set_active_model(callback: CallbackQuery):
    if not await is_user_admin(callback.from_user.id):
        return
        
    # data format: set_model_provider:model_name
    data = callback.data.split("_", 2)[2] # gives 'gemini:gemini-3.1-flash-lite'
    provider, model_name = data.split(":", 1)
    
    async with AsyncSessionLocal() as session:
        from app.db.models import SystemConfig
        config = await session.get(SystemConfig, "active_model")
        if not config:
            config = SystemConfig(key="active_model", value=f"{provider}:{model_name}")
            session.add(config)
        else:
            config.value = f"{provider}:{model_name}"
        await session.commit()
        
    try:
        await callback.message.edit_text(f"✅ <b>Tizim modeli muvaffaqiyatli o'zgartirildi!</b>\n\nProvayder: <b>{provider.capitalize()}</b>\nModel: <b>{model_name}</b>", reply_markup=get_user_keyboard(True))
    except TelegramBadRequest:
        pass
    await callback.answer()

@router.callback_query(F.data == "admin_add_admin")
async def admin_add_admin(callback: CallbackQuery, state: FSMContext):
    if not await is_user_admin(callback.from_user.id):
        await callback.answer("Sizga ruxsat yo'q!", show_alert=True)
        return
        
    await callback.message.edit_text(
        "👑 <b>Yangi adminning Telegram ID raqamini kiriting:</b>\n<i>Masalan: 123456789</i>",
        reply_markup=get_cancel_keyboard()
    )
    await state.set_state(AdminState.waiting_for_admin_id)
    await callback.answer()

@router.message(AdminState.waiting_for_admin_id)
async def process_admin_add(message: Message, state: FSMContext):
    if not await is_user_admin(message.from_user.id):
        return
        
    try:
        new_admin_id = int(message.text.strip())
    except ValueError:
        await message.answer("⚠️ Iltimos, faqat raqamlardan iborat to'g'ri ID kiriting.", reply_markup=get_cancel_keyboard())
        return
        
    async with AsyncSessionLocal() as session:
        user = await session.get(User, new_admin_id)
        if not user:
            # Agar foydalanuvchi hali botga start bosmagan bo'lsa, uni yaratamiz
            user = User(id=new_admin_id, full_name="Yangi Admin", is_admin=True, is_active=True)
            session.add(user)
        else:
            user.is_admin = True
        await session.commit()
        
    await message.answer(f"✅ <b>Foydalanuvchi ({new_admin_id}) muvaffaqiyatli admin darajasiga ko'tarildi!</b>", reply_markup=get_user_keyboard(True))
    try:
        await bot.send_message(new_admin_id, "🎉 <b>Tabriklaymiz! Siz endi ushbu botning administratorisiz!</b>\nMenyuni ko'rish uchun /start ni bosing.")
    except Exception:
        pass
        
    await state.clear()

@router.callback_query(F.data == "admin_broadcast")
async def admin_broadcast(callback: CallbackQuery, state: FSMContext):
    if not await is_user_admin(callback.from_user.id):
        await callback.answer("Sizga ruxsat yo'q!", show_alert=True)
        return
        
    await callback.message.edit_text(
        "📢 <b>Barcha foydalanuvchilarga yuboriladigan xabarni kiriting:</b>\n<i>Bekor qilish uchun pastdagi tugmani bosing.</i>",
        reply_markup=get_cancel_keyboard()
    )
    await state.set_state(AdminState.waiting_for_broadcast)
    await callback.answer()

@router.message(AdminState.waiting_for_broadcast)
async def process_broadcast(message: Message, state: FSMContext):
    if not await is_user_admin(message.from_user.id):
        return
        
    broadcast_text = message.html_text
    
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User).where(User.is_active == True))
        users = result.scalars().all()
        
    success = 0
    fail = 0
    await message.answer("⏳ <i>Xabar yuborilmoqda...</i>")
    
    for u in users:
        if u.id == settings.ADMIN_USER_ID:
            continue
        try:
            await bot.send_message(u.id, f"🔔 <b>Admindan xabar:</b>\n\n{broadcast_text}")
            success += 1
        except Exception:
            fail += 1
            
    await message.answer(
        f"✅ <b>Xabar yuborish yakunlandi.</b>\n"
        f"🟢 Muvaffaqiyatli: {success} ta\n"
        f"🔴 Xatolik (Bloklaganlar): {fail} ta",
        reply_markup=get_user_keyboard(True)
    )
    await state.clear()

dp.include_router(router)

async def send_to_admin(text: str):
    chunks = split_html_message(text, max_length=3800)
    for index, chunk in enumerate(chunks):
        send_text = f"<i>(Davomi...)</i>\n\n{chunk}" if index > 0 else chunk
        try:
            await bot.send_message(chat_id=settings.ADMIN_USER_ID, text=send_text, parse_mode=ParseMode.HTML)
        except Exception as e:
            logger.error(f"Adminga yuborishda xato: {e}")

async def start_bot():
    logger.info("🤖 Bot Admin Panel ishga tushdi...")
    await dp.start_polling(bot)