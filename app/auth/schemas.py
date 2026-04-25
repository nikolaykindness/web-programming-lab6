from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime


class UserRegister(BaseModel):
    """
    DTO для регистрации нового пользователя.
    """
    email: EmailStr = Field(
        ...,
        description="Email пользователя (валидный формат email)",
        examples=["user@example.com"],
        json_schema_extra={"example": "user@example.com"}
    )
    password: str = Field(
        ...,
        min_length=6,
        max_length=100,
        description="Пароль (минимум 6 символов, максимум 100)",
        examples=["securePassword123"],
        json_schema_extra={"example": "securePassword123"}
    )
    display_name: Optional[str] = Field(
        None,
        description="Отображаемое имя пользователя (опционально)",
        examples=["Иван Иванов"],
        json_schema_extra={"example": "Иван Иванов"}
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "email": "user@example.com",
                "password": "securePassword123",
                "display_name": "Иван Иванов"
            }
        }
    }


class UserLogin(BaseModel):
    """
    DTO для входа в систему.
    """
    email: EmailStr = Field(
        ...,
        description="Email пользователя",
        examples=["user@example.com"],
        json_schema_extra={"example": "user@example.com"}
    )
    password: str = Field(
        ...,
        description="Пароль пользователя",
        examples=["securePassword123"],
        json_schema_extra={"example": "securePassword123"}
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "email": "user@example.com",
                "password": "securePassword123"
            }
        }
    }


class UserOut(BaseModel):
    """
    DTO для ответа с данными пользователя.
    Чувствительные поля (hashed_password, refresh_tokens) исключены.
    """
    id: str = Field(
        ...,
        description="Уникальный идентификатор пользователя (ObjectId MongoDB)",
        examples=["507f1f77bcf86cd799439011"],
        json_schema_extra={"example": 1}
    )
    email: str = Field(
        ...,
        description="Email пользователя",
        examples=["user@example.com"],
        json_schema_extra={"example": "user@example.com"}
    )
    display_name: Optional[str] = Field(
        None,
        description="Отображаемое имя (может быть null)",
        examples=["Иван Иванов"],
        json_schema_extra={"example": "Иван Иванов"}
    )
    is_active: bool = Field(
        ...,
        description="Активен ли пользователь (true — активен, false — заблокирован)",
        examples=[True],
        json_schema_extra={"example": True}
    )
    created_at: datetime = Field(
        ...,
        description="Дата и время регистрации (ISO 8601, UTC)",
        examples=["2026-04-24T12:00:00Z"],
        json_schema_extra={"example": "2026-04-24T12:00:00Z"}
    )

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "id": 1,
                "email": "user@example.com",
                "display_name": "Иван Иванов",
                "is_active": True,
                "created_at": "2026-04-24T12:00:00Z"
            }
        }
    }


class TokenResponse(BaseModel):
    """
    DTO для ответа с токенами (используется при отладке).
    В реальном приложении токены передаются в HttpOnly cookies.
    """
    access_token: str = Field(
        ...,
        description="JWT Access Token (15 минут)",
        examples=["eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."],
        json_schema_extra={"example": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."}
    )
    refresh_token: str = Field(
        ...,
        description="JWT Refresh Token (7 дней)",
        examples=["eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."],
        json_schema_extra={"example": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."}
    )
    token_type: str = Field(
        "bearer",
        description="Тип токена (всегда bearer)",
        examples=["bearer"],
        json_schema_extra={"example": "bearer"}
    )


class MessageResponse(BaseModel):
    """
    DTO для простого сообщения-ответа.
    Используется для logout, refresh и других операций.
    """
    message: str = Field(
        ...,
        description="Текстовое сообщение о результате операции",
        examples=["Logged out", "Tokens refreshed", "OAuth login successful"],
        json_schema_extra={"example": "Logged out"}
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "message": "Logged out"
            }
        }
    }