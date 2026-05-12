import logging
import sys
import re

class SensitiveDataFilter(logging.Filter):
    """Loglar ichida token va API kalitlar chiqib ketishini oldini oluvchi filter"""
    def filter(self, record):
        try:
            from app.core.config import settings
            secrets = [
                settings.TELEGRAM_BOT_TOKEN,
                settings.AI_API_KEY,
                settings.TELEGRAM_API_HASH
            ]
            message = str(record.getMessage())
            for secret in secrets:
                if secret and len(secret) > 5:
                    message = message.replace(secret, "***MASKED***")
            record.msg = message
            record.args = ()
        except Exception:
            # Agar sozlamalarni o'qishda xato bo'lsa, xavfsizlik uchun oddiy filtr ishlaydi
            message = str(record.getMessage())
            if "token=" in message.lower() or "api_key=" in message.lower():
                return False
        return True

def setup_logger():
    custom_logger = logging.getLogger("TeleMonitor")
    custom_logger.setLevel(logging.INFO)
    
    handler = logging.StreamHandler(sys.stdout)
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    handler.setFormatter(formatter)
    
    handler.addFilter(SensitiveDataFilter())
    custom_logger.addHandler(handler)
    
    return custom_logger

logger = setup_logger()