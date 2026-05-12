# 🤖 AI Kanal Monitor Bot (SaaS)

**AI Kanal Monitor** — bu Telegram kanallaridagi yangiliklarni avtomatik ravishda Sun'iy Idrok (Google Gemini) yordamida tahlil qilib, tarjima qilib va foydalanuvchining qiziqishlariga moslab yetkazib beruvchi innovatsion tizim. Ushbu loyiha bitta Telethon (eshituvchi akkaunt) va bitta Aiogram (boshqaruvchi bot) orqali ishlaydigan ko'p foydalanuvchili (SaaS) platformadir.

---

## 🌟 Asosiy Imkoniyatlar

### 👤 Foydalanuvchilar uchun:
- **Kanal So'rash:** O'zlari kuzatishni istagan istalgan ochiq yoki yopiq kanalni qo'shish so'rovini yuborish.
- **Aqlli Filtr (Prompt):** Har bir kanal uchun alohida filtr o'rnatish. Masalan: *"Faqat sport haqidagi xabarlar"*, *"IT va sun'iy idrokka oid xabarlar"*. Agar post filtrga mos kelmasa, tizim uni foydalanuvchiga yubormaydi (jonga tegmaydi).
- **O'zbek tiliga chiroyli tarjima:** AI xabarni shunchaki tarjima qilibgina qolmay, mohiyatini tushuntirib, Markdown formatda, chiroyli sarlavha bilan taqdim etadi.
- **Oson Boshqaruv:** O'z kanallarini ko'rish va istalgan vaqtda kerakmas kanaldan obunani bekor qilish (`➖ O'chirish`).
- **Tungi Rejim:** (Tez kunda) Tunda kelgan xabarlarni saqlab, ertalab bitta qilib xulosa ko'rinishida yuborish.

### 🛡 Admin uchun (To'liq Nazorat):
- **So'rovlarni Tasdiqlash/Rad etish:** Spamlarning oldini olish uchun foydalanuvchilar kanalni to'g'ridan-to'g'ri o'zlariga qo'sha olmaydi. Barcha so'rovlar adminga keladi.
- **Xavfsiz Telethon Obunasi:** Admin so'rovni tasdiqlashdan oldin o'z akkauntidan kanalga qo'shiladi. Bu Telethon akkauntining bloklanish xavfini minimal darajaga tushiradi.
- **Avto-Tasdiqlash (Duplikatlar):** Agar biror kanal avval kimdir tomonidan tasdiqlangan bo'lsa va bazada faol bo'lsa, keyingi shu kanalni so'raganlarga adminni bezovta qilmasdan avtomatik ruxsat beriladi.
- **Barcha Kanallarni Boshqarish:** `🌐 Barcha kanallar` tugmasi orqali qaysi kanalda qancha obunachi borligini ko'rish.
- **Global O'chirish (`🗑 Global o'chirish`):** Kanalni bazadan butunlay tozalab tashlash. Bunda shu kanalga obuna bo'lgan barcha foydalanuvchilarga ogohlantirish xati yuboriladi.
- **Statistika:** Tizimda nechta obunachi, qancha kanal va nechta xabar qayta ishlanganini monitoring qilish.
- **Xabar Tarqatish:** Bot orqali barcha foydalanuvchilarga ommaviy xabarnoma (Broadcast) yuborish.
- **O'lik Kanallarni Tozalash:** Agar biror kanalni hamma foydalanuvchilar tark etsa, tizim adminga o'sha kanaldan (Telethondan) chiqib ketishni avtomatik tavsiya qiladi.

---

## 🛠 Texnologiyalar Steki

- **Dasturlash tili:** Python 3.11+
- **Bot kutubxonasi:** Aiogram 3.x
- **User Client:** Telethon 1.x
- **Ma'lumotlar Bazasi:** SQLite (Asinxron xotira: `aiosqlite`)
- **ORM:** SQLAlchemy 2.0+
- **Sun'iy Idrok:** Google Generative AI (Gemini 1.5 Flash)
- **Rasmdan matn o'qish:** Tesseract OCR (`pytesseract`)

---

## ⚙️ Loyihani Ishga Tushirish

### 1. Talablar
Kompyuteringizda quyidagilar o'rnatilgan bo'lishi shart:
- Python 3.11 yoki undan yuqori.
- (Ixtiyoriy) Agar rasm ichidagi matnlarni AI ga o'qitmoqchi bo'lsangiz: Tesseract OCR o'rnatilgan va uning yo'li tizimga qo'shilgan bo'lishi kerak.

### 2. O'rnatish jarayoni
Loyihani yuklab oling va virtual muhit yarating:
```bash
git clone https://github.com/your-username/ai_telemonitor.git
cd ai_telemonitor
python -m venv venv
```

Muhitni faollashtirish (Windows uchun):
```bash
venv\Scripts\activate
```

Kerakli kutubxonalarni o'rnatish:
```bash
pip install -r requirements.txt
```

### 3. Konfiguratsiya (.env)
Loyiha papkasida `.env` faylini yarating va o'z ma'lumotlaringizni kiriting:
```ini
TELEGRAM_API_ID=sizning_api_id
TELEGRAM_API_HASH=sizning_api_hash
TELEGRAM_BOT_TOKEN=1234567890:AAH...bot_tokeningiz
AI_API_KEY=AIzaSy...gemini_api_kalitingiz
ADMIN_USER_ID=sizning_telegram_id_raqamingiz # (Misol: 123456789)
```

### 4. Dasturni Ishga Tushirish
Barcha ma'lumotlar kiritilgach, quyidagi buyruqni bering:
```bash
python app/main.py
```
> **Muhim:** Dasturni birinchi marta ishga tushirganingizda Terminal sizdan **Telefon raqamingizni** va Telegram ga kelgan **Tasdiqlash kodini** kiritishingizni so'raydi (Telethon seansini yaratish uchun). Bu amal bir marta qilinadi va `monitor_session.session` fayliga xavfsiz saqlanadi.

---

## 📂 Loyiha Tuzilmasi

```text
ai_telemonitor/
│
├── app/
│   ├── core/           # Sozlamalar va Logger (.env ni o'qiydi)
│   ├── db/             # Ma'lumotlar bazasi modellari (SQLAlchemy)
│   ├── services/
│   │   ├── ai_service.py    # Gemini AI logikasi va Filtrlar
│   │   ├── bot_service.py   # Aiogram 3 (Admin panel va interfeys)
│   │   ├── ocr_service.py   # Rasmlardan matn o'qish (Tesseract)
│   │   └── user_client.py   # Telethon (Kanallarni eshitish va tarqatish)
│   ├── utils/
│   │   └── text_utils.py    # Matnlarni va URL larni formatlash/qirqish
│   └── main.py         # Asosiy ishga tushiruvchi fayl
│
├── .env                # Maxfiy kalitlar fayli (Git ga qo'shilmaydi)
├── requirements.txt    # Kerakli modullar ro'yxati
└── README.md           # Qo'llanma
```

---

## 📝 Formatlash va Muammolarni Hal etish
- **HTML va Markdown muammosi:** Tizim `ParseMode.MARKDOWN` da ishlaydi. 4000 belgidan uzun AI tahlillari Markdown (masalan `*` va `_`) belgilarini "havoda qoldirmasdan" aqlli tarzda `text_utils.py` yordamida qismlarga bo'linadi va xatosiz yetkaziladi.
- **Linklarni standartlash:** Foydalanuvchi qanday link bersa ham (`https://t.me/kunuz` yoki `t.me/kunuz`), tizim uni tozalab standart `@kunuz` formatiga o'tkazadi va bazada takrorlanishlarning oldi olinadi.

**© 2026 AI Kanal Monitor Tizimi.**
