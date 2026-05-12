from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.core.config import settings

# Asinxron engine yaratish
engine = create_async_engine(settings.DATABASE_URL, echo=False)

# Ma'lumotlar bazasi bilan ishlash uchun sessiya fabrikasi
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)