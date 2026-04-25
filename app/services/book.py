"""
Сервис для работы с книгами через MongoDB (Beanie ODM).
Аналог старого сервиса, но без SQLAlchemy-сессий.
"""

from typing import Optional, Tuple, List
from datetime import datetime, timezone
from app.models.mongo_book import Book
from app.schemas.book import BookCreate, BookUpdate, BookOut
from app.cache.redis_client import redis_client


def _invalidate_book_cache():
    """Инвалидирует все ключи кеша, связанные со списками книг."""
    redis_client.delete_by_pattern("wp:books:list:*")


async def get_books(
    page: int = 1,
    limit: int = 10,
    filter_status: str = None
) -> Tuple[List[Book], dict]:
    """
    Получает список книг с пагинацией через MongoDB.
    Сначала проверяет кеш Redis, потом запрашивает MongoDB.
    """
    cache_key = f"wp:books:list:page:{page}:limit:{limit}"
    if filter_status:
        cache_key += f":status:{filter_status}"
    
    # Проверяем кеш
    cached = redis_client.get(cache_key)
    if cached:
        books = [BookOut(**item) for item in cached["data"]]
        return books, cached["meta"]
    
    # Строим фильтр для MongoDB
    query = {"is_deleted": False}
    if filter_status:
        query["status"] = filter_status
    
    # Считаем общее количество
    total = await Book.find(query).count()
    total_pages = (total + limit - 1) // limit if total > 0 else 0
    offset = (page - 1) * limit
    
    # Запрашиваем документы с пагинацией
    book_docs = await Book.find(query).sort("+created_at").skip(offset).limit(limit).to_list()
    
    meta = {"total": total, "page": page, "limit": limit, "total_pages": total_pages}
    
    # Сериализуем для кеша
    books_data = [
        {
            "id": str(doc.id),
            "title": doc.title,
            "description": doc.description,
            "status": doc.status,
            "author_name": doc.author_name,
            "created_at": doc.created_at.isoformat() if doc.created_at else None,
            "updated_at": doc.updated_at.isoformat() if doc.updated_at else None,
        }
        for doc in book_docs
    ]
    
    # Сохраняем в кеш
    redis_client.set(cache_key, {"data": books_data, "meta": meta})
    
    # Конвертируем в Pydantic-схемы для ответа
    books = [BookOut(**data) for data in books_data]
    return books, meta


async def get_book_by_id(book_id: str) -> Optional[Book]:
    """Получает книгу по ID (строка, ObjectId)."""
    from bson import ObjectId
    try:
        obj_id = ObjectId(book_id)
        book = await Book.find_one({"_id": obj_id, "is_deleted": False})
        return book
    except Exception:
        return None

async def create_book(book_data: BookCreate, user_id: str) -> Book:
    """Создаёт книгу и инвалидирует кеш списков."""
    book = Book(
        title=book_data.title,
        description=book_data.description,
        status=book_data.status or "draft",
        author_name=book_data.author_name,
        user_id=user_id,
    )
    await book.insert()
    book.id = str(book.id)
    _invalidate_book_cache()
    return book


async def update_book(book_id: str, book_data: BookUpdate) -> Optional[Book]:
    """Обновляет книгу и инвалидирует кеш."""
    from bson import ObjectId
    try:
        obj_id = ObjectId(book_id)
        book = await Book.find_one({"_id": obj_id, "is_deleted": False})
        if not book:
            return None
        
        # Обновляем только переданные поля
        update_dict = book_data.model_dump(exclude_unset=True)
        for field, value in update_dict.items():
            setattr(book, field, value)
        book.updated_at = datetime.now(timezone.utc)
        
        await book.save()
        book.id = str(book.id)
        _invalidate_book_cache()
        redis_client.delete(f"wp:books:detail:{book_id}")
        return book
    except Exception:
        return None

async def soft_delete_book(book_id: str) -> Optional[bool]:
    """Мягко удаляет книгу и инвалидирует кеш."""
    from bson import ObjectId
    try:
        obj_id = ObjectId(book_id)
        book = await Book.find_one({"_id": obj_id, "is_deleted": False})
        if not book:
            return None
        
        book.is_deleted = True
        book.updated_at = datetime.now(timezone.utc)
        await book.save()
        
        _invalidate_book_cache()
        redis_client.delete(f"wp:books:detail:{book_id}")
        return True
    except Exception:
        return None