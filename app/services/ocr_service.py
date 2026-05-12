import pytesseract
from PIL import Image
import os
import asyncio
from app.core.logger import logger
from app.core.config import settings

# Tesseract yo'lini sozlash
if settings.TESSERACT_CMD:
    pytesseract.pytesseract.tesseract_cmd = settings.TESSERACT_CMD
elif os.name == 'nt':
    # Windows uchun default yo'l, agar .env da ko'rsatilmagan bo'lsa
    default_path = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
    if os.path.exists(default_path):
        pytesseract.pytesseract.tesseract_cmd = default_path

async def extract_text_from_image(image_path: str) -> str:
    """Rasmdan matnni asinxron o'qib olish va rasmni o'chirib tashlash"""
    try:
        if not os.path.exists(image_path):
            return ""

        # O'qish jarayoni bloklanib qolmasligi uchun uni alohida thread-da bajaramiz
        text = await asyncio.to_thread(pytesseract.image_to_string, Image.open(image_path))
        
        # O'qib bo'lingach, xotirani to'ldirmaslik uchun rasmni o'chiramiz
        os.remove(image_path)
        
        return text.strip()
    except Exception as e:
        logger.error(f"OCR o'qishda xatolik: {e}")
        return ""