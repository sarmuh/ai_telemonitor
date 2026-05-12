from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy import String, Integer, DateTime, Boolean, ForeignKey, Text
from typing import List, Optional
import datetime

class Base(DeclarativeBase):
    pass

class SystemConfig(Base):
    """Tizimning dinamik sozlamalari (masalan, tanlangan AI model)"""
    __tablename__ = "system_config"

    key: Mapped[str] = mapped_column(String(50), primary_key=True)
    value: Mapped[str] = mapped_column(String(255), nullable=True)

class User(Base):
    """Bot foydalanuvchilari va ularning sozlamalari"""
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True) # Telegram User ID (o'zini saqlaymiz)
    full_name: Mapped[str] = mapped_column(String(100), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True) # Botni bloklagan bo'lsa False bo'ladi
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    night_mode: Mapped[bool] = mapped_column(Boolean, default=False) # Tungi rejim
    max_channels: Mapped[int] = mapped_column(Integer, default=5) # Foydalanuvchi qo'sha oladigan kanallar soni
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.utcnow)

    # Relationships
    subscriptions: Mapped[List["UserChannel"]] = relationship(back_populates="user", cascade="all, delete-orphan")

class Channel(Base):
    """Telethon obuna bo'lgan barcha global kanallar"""
    __tablename__ = "channels"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    identifier: Mapped[str] = mapped_column(String(100), unique=True, index=True) # @username yoki ID
    title: Mapped[str] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True) # Telethon obuna holati
    added_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.utcnow)

    # Relationships
    subscribers: Mapped[List["UserChannel"]] = relationship(back_populates="channel", cascade="all, delete-orphan")

class UserChannel(Base):
    """Foydalanuvchi va Kanal o'rtasidagi bog'liqlik (Obunalar)"""
    __tablename__ = "user_channels"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    channel_id: Mapped[int] = mapped_column(ForeignKey("channels.id", ondelete="CASCADE"), index=True)
    
    status: Mapped[str] = mapped_column(String(20), default="pending") # pending, approved, rejected
    filter_prompt: Mapped[Optional[str]] = mapped_column(Text, nullable=True) # AI uchun qanday xabarlar kerakligi
    
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.utcnow)

    # Relationships
    user: Mapped["User"] = relationship(back_populates="subscriptions")
    channel: Mapped["Channel"] = relationship(back_populates="subscribers")

class ProcessedPost(Base):
    """Qayta ishlangani xabarlar tarixi (duplikatlarning oldini olish uchun)"""
    __tablename__ = "processed_posts"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    channel_identifier: Mapped[str] = mapped_column(String(100), index=True) # @username yoki ID
    message_id: Mapped[int] = mapped_column(Integer, index=True)
    processed_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.utcnow)
