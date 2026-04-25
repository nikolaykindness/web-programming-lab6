from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class BookCreate(BaseModel):
    """
    DTO для создания новой книги.
    """
    title: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Название книги (обязательное поле, от 1 до 255 символов)",
        examples=["Война и мир"],
        json_schema_extra={"example": "Война и мир"}
    )
    description: Optional[str] = Field(
        None,
        description="Описание книги (опционально)",
        examples=["Роман-эпопея Льва Толстого о войне 1812 года"],
        json_schema_extra={"example": "Роман-эпопея Льва Толстого"}
    )
    status: Optional[str] = Field(
        "draft",
        description="Статус книги: draft (черновик, по умолчанию) или published (опубликована)",
        examples=["draft", "published"],
        json_schema_extra={"example": "draft"}
    )
    author_name: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Имя автора книги (обязательное поле, от 1 до 255 символов)",
        examples=["Лев Толстой"],
        json_schema_extra={"example": "Лев Толстой"}
    )


class BookUpdate(BaseModel):
    """
    DTO для обновления существующей книги (все поля опциональны).
    Используется как для PUT (полное обновление), так и для PATCH (частичное обновление).
    """
    title: Optional[str] = Field(
        None,
        min_length=1,
        max_length=255,
        description="Новое название книги (если нужно изменить)",
        examples=["Война и мир (переиздание)"],
        json_schema_extra={"example": "Война и мир (переиздание)"}
    )
    description: Optional[str] = Field(
        None,
        description="Новое описание книги (если нужно изменить)",
        examples=["Обновлённое описание"],
        json_schema_extra={"example": "Обновлённое описание"}
    )
    status: Optional[str] = Field(
        None,
        description="Новый статус книги: draft или published (если нужно изменить)",
        examples=["published"],
        json_schema_extra={"example": "published"}
    )
    author_name: Optional[str] = Field(
        None,
        min_length=1,
        max_length=255,
        description="Новое имя автора (если нужно изменить)",
        examples=["Л. Н. Толстой"],
        json_schema_extra={"example": "Л. Н. Толстой"}
    )


class BookOut(BaseModel):
    """
    DTO для ответа с данными книги (только для чтения).
    Чувствительные поля (is_deleted, user_id) исключены.
    ID в MongoDB — строка (ObjectId).
    """
    id: str = Field(
        ...,
        description="Уникальный идентификатор книги (ObjectId MongoDB)",
        examples=["507f1f77bcf86cd799439011"],
        json_schema_extra={"example": "507f1f77bcf86cd799439011"}
    )
    title: str = Field(
        ...,
        description="Название книги",
        examples=["Война и мир"],
        json_schema_extra={"example": "Война и мир"}
    )
    description: Optional[str] = Field(
        None,
        description="Описание книги (может быть null)",
        examples=["Роман-эпопея"],
        json_schema_extra={"example": "Роман-эпопея"}
    )
    status: str = Field(
        ...,
        description="Текущий статус книги (draft или published)",
        examples=["published"],
        json_schema_extra={"example": "published"}
    )
    author_name: str = Field(
        ...,
        description="Имя автора книги",
        examples=["Лев Толстой"],
        json_schema_extra={"example": "Лев Толстой"}
    )
    created_at: datetime = Field(
        ...,
        description="Дата и время создания книги (ISO 8601, UTC)",
        examples=["2026-04-24T12:00:00Z"],
        json_schema_extra={"example": "2026-04-24T12:00:00Z"}
    )
    updated_at: Optional[datetime] = Field(
        None,
        description="Дата и время последнего обновления (null, если книга не обновлялась)",
        examples=["2026-04-24T13:00:00Z"],
        json_schema_extra={"example": None}
    )

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "id": "507f1f77bcf86cd799439011",
                "title": "Война и мир",
                "description": "Роман-эпопея",
                "status": "published",
                "author_name": "Лев Толстой",
                "created_at": "2026-04-24T12:00:00Z",
                "updated_at": None
            }
        }
    }


class PaginatedBooks(BaseModel):
    """
    DTO для ответа со списком книг и мета-информацией о пагинации.
    """
    data: List[BookOut] = Field(
        ...,
        description="Массив книг на текущей странице",
        json_schema_extra={
            "example": [
                {
                    "id": "507f1f77bcf86cd799439011",
                    "title": "Война и мир",
                    "description": "Роман-эпопея",
                    "status": "published",
                    "author_name": "Лев Толстой",
                    "created_at": "2026-04-24T12:00:00Z",
                    "updated_at": None
                }
            ]
        }
    )
    meta: dict = Field(
        ...,
        description="Мета-информация о пагинации (total, page, limit, total_pages)",
        json_schema_extra={
            "example": {
                "total": 100,
                "page": 1,
                "limit": 10,
                "total_pages": 10
            }
        }
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "data": [
                    {
                        "id": "507f1f77bcf86cd799439011",
                        "title": "Война и мир",
                        "description": "Роман-эпопея",
                        "status": "published",
                        "author_name": "Лев Толстой",
                        "created_at": "2026-04-24T12:00:00Z",
                        "updated_at": None
                    }
                ],
                "meta": {
                    "total": 100,
                    "page": 1,
                    "limit": 10,
                    "total_pages": 10
                }
            }
        }
    }