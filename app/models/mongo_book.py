"""
Модели MongoDB с использованием Beanie ODM.
Аналог SQLAlchemy-моделей, но для документной БД.
"""

from datetime import datetime, timezone
from typing import Optional, List
from beanie import Document, Indexed
from pydantic import Field
from bson import ObjectId


class Book(Document):
    """Модель книги в MongoDB."""
    
    title: str = Field(..., min_length=1, max_length=255, description="Название книги")
    description: Optional[str] = Field(None, description="Описание")
    status: str = Field(default="draft", description="Статус: draft или published")
    author_name: str = Field(..., description="Имя автора")
    user_id: Optional[str] = Field(None, description="ID владельца (пользователя)")
    is_deleted: bool = Field(default=False, description="Флаг мягкого удаления")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: Optional[datetime] = Field(None)

    class Settings:
        name = "books"  # Название коллекции в MongoDB


class RefreshToken(Document):
    """Модель refresh-токена в MongoDB."""
    
    user_id: str = Field(..., description="ID пользователя")
    token_hash: str = Field(..., description="Хеш токена")
    expires_at: datetime = Field(..., description="Срок действия")
    is_revoked: bool = Field(default=False, description="Отозван ли токен")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "refresh_tokens"


class User(Document):
    """Модель пользователя в MongoDB."""
    
    email: str = Field(..., description="Email пользователя")
    display_name: Optional[str] = Field(None, description="Отображаемое имя")
    hashed_password: Optional[str] = Field(None, description="Хеш пароля (может быть пустым для OAuth)")
    is_active: bool = Field(default=True)
    is_deleted: bool = Field(default=False)
    
    # OAuth поля
    yandex_id: Optional[str] = Field(None, description="ID в Яндексе")
    vk_id: Optional[str] = Field(None, description="ID в VK")
    
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: Optional[datetime] = Field(None)

    class Settings:
        name = "users"
        indexes = [
            "email",  # Индекс для быстрого поиска по email
        ]