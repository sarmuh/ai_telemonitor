import google.generativeai as genai
from groq import AsyncGroq
from app.core.config import settings
from app.core.logger import logger
from sqlalchemy import select
from app.db.database import AsyncSessionLocal
from app.db.models import SystemConfig
import asyncio

genai.configure(api_key=settings.AI_API_KEY)

# Init Groq client if key is available
groq_client = None
if settings.GROQ_API_KEY:
    try:
        groq_client = AsyncGroq(api_key=settings.GROQ_API_KEY)
    except Exception as e:
        logger.error(f"Groq client init xatosi: {e}")

SYSTEM_PROMPT = """
You are a Senior Software Engineer and an Experienced Mentor.
You will be given the text of a post from a Telegram channel. Your task is to translate it into Uzbek and explain its core essence deeply and fluently. Write your response ONLY in Telegram Markdown format. Do not use any HTML tags (such as <b>, <i>, etc.). 
IMPORTANT: You must provide your final answer strictly in UZBEK.

REQUIREMENTS:
1. TEXT LENGTH: No matter how long the text is, do not shorten its core meaning. Preserve all information completely. The system will send it in parts if necessary.
2. EXPLANATION: Explain what the post is about, what problem it solves, and why it is important by weaving simple, real-life examples into the text if it is a complex topic. The reader should understand everything on the first read.
3. FORMATTING: Highlight important parts and terms using *bold text*. Separate the main ideas into distinct paragraphs.
4. TONE: Write in a friendly and understandable, yet highly professional tone. Avoid using excessive emojis.
5. NO SHORTENING: Do not omit a single thought from the original text. Do not summarize or abbreviate; strive to convey the full meaning as much as possible.
6. At the beginning of each topic, write the heading inside *...* tags (to make it bold).
7. Highlight important words by wrapping them in *...*.
8. When using technical terms, provide brief explanations for them in sections that might be harder to understand.
"""

async def get_active_model():
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(SystemConfig).where(SystemConfig.key == "active_model"))
        config = result.scalars().first()
        if config and config.value:
            parts = config.value.split(":")
            if len(parts) == 2:
                return parts[0], parts[1]
    # Default model
    return "gemini", "gemini-3.1-flash-lite"

async def analyze_post(text: str, image_text: str = None, filter_prompt: str = None) -> str:
    content = f"Post matni:\n{text}\n\n"
    if image_text:
        content += f"Rasmdan o'qilgan qoshimcha matn:\n{image_text}\n"

    prompt = SYSTEM_PROMPT
    if filter_prompt:
        prompt += f"\n\nMUHIM FILTR:\nFoydalanuvchi faqat mana shu mavzudagi xabarlarni xohlaydi: '{filter_prompt}'. Agar berilgan post ushbu mavzuga umuman mos kelmasa yoki qiziq bo'lmasa, faqatgina 'IGNORE_POST' deb javob qaytar (boshqa hech narsa yozma). Agar mos kelsa, odatdagidek tarjima va tahlil qilib ber."

    provider, model_name = await get_active_model()

    for attempt in range(3):
        try:
            if provider == "groq":
                if not groq_client:
                    return "❌ Groq API kaliti kiritilmagan. .env faylida GROQ_API_KEY ni tekshiring."
                
                response = await groq_client.chat.completions.create(
                    model=model_name,
                    messages=[
                        {"role": "system", "content": prompt},
                        {"role": "user", "content": content}
                    ],
                    temperature=0.7,
                )
                return response.choices[0].message.content
            else:
                model = genai.GenerativeModel(model_name)
                response = await model.generate_content_async(
                    contents=f"{prompt}\n\n{content}",
                    request_options={"timeout": 120}
                )
                return response.text
        except Exception as e:
            logger.error(f"AI Analiz xatosi ({provider}/{model_name} Urinish {attempt+1}/3): {e}")
            await asyncio.sleep(3)
            
    return "❌ AI postni analiz qilishda uzoq vaqt ushlanib qoldi yoki xatolik yuz berdi."