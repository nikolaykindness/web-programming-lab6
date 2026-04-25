from fastapi import APIRouter, Depends, Query, HTTPException, Path
from app.auth.dependencies import get_current_user
from app.models.mongo_book import User
from app.schemas.book import BookCreate, BookUpdate, BookOut, PaginatedBooks
from app.services import book as book_service

router = APIRouter(prefix="/books", tags=["📚 Книги"])


@router.get(
    "/",
    response_model=PaginatedBooks,
    summary="Получить список книг",
    description="Возвращает список активных (не удалённых) книг с пагинацией. Поддерживает фильтрацию по статусу.",
    responses={
        200: {"description": "Успешный ответ со списком книг и мета-информацией"},
    }
)
async def list_books(
    page: int = Query(1, ge=1, description="Номер страницы"),
    limit: int = Query(10, ge=1, le=100, description="Количество книг на странице"),
    status: str = Query(None, description="Фильтр по статусу (draft/published)"),
):
    books, meta = await book_service.get_books(page=page, limit=limit, filter_status=status)
    return {"data": books, "meta": meta}


@router.get(
    "/{book_id}",
    response_model=BookOut,
    summary="Получить книгу по ID",
    description="Возвращает книгу по её уникальному идентификатору.",
    responses={
        200: {"description": "Книга найдена"},
        404: {"description": "Книга не найдена или удалена"},
    }
)
async def get_book(
    book_id: str = Path(..., description="ID книги (ObjectId)"),
):
    book = await book_service.get_book_by_id(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return book


@router.post(
    "/",
    response_model=BookOut,
    status_code=201,
    summary="Создать новую книгу",
    description="Создаёт новую книгу. Требуется авторизация.",
    responses={
        201: {"description": "Книга успешно создана"},
        401: {"description": "Не авторизован"},
    }
)
async def create_book(
    book: BookCreate,
    current_user: User = Depends(get_current_user),
):
    return await book_service.create_book(book, str(current_user.id))


@router.put(
    "/{book_id}",
    response_model=BookOut,
    summary="Полное обновление книги (PUT)",
    description="Полностью заменяет все поля книги. Только владелец.",
    responses={
        200: {"description": "Книга обновлена"},
        401: {"description": "Не авторизован"},
        403: {"description": "Не владелец книги"},
        404: {"description": "Книга не найдена"},
    }
)
async def full_update(
    book_id: str = Path(..., description="ID книги"),
    book: BookCreate = ...,
    current_user: User = Depends(get_current_user),
):
    existing = await book_service.get_book_by_id(book_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Book not found")
    if existing.user_id != str(current_user.id):
        raise HTTPException(status_code=403, detail="Not your book")
    
    return await book_service.update_book(book_id, BookUpdate(**book.model_dump()))


@router.patch(
    "/{book_id}",
    response_model=BookOut,
    summary="Частичное обновление книги (PATCH)",
    description="Обновляет только указанные поля книги. Только владелец.",
    responses={
        200: {"description": "Книга обновлена"},
        401: {"description": "Не авторизован"},
        403: {"description": "Не владелец книги"},
        404: {"description": "Книга не найдена"},
    }
)
async def partial_update(
    book_id: str = Path(..., description="ID книги"),
    book: BookUpdate = ...,
    current_user: User = Depends(get_current_user),
):
    existing = await book_service.get_book_by_id(book_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Book not found")
    if existing.user_id != str(current_user.id):
        raise HTTPException(status_code=403, detail="Not your book")
    
    return await book_service.update_book(book_id, book)


@router.delete(
    "/{book_id}",
    status_code=204,
    summary="Мягкое удаление книги",
    description="Помечает книгу как удалённую (is_deleted=true). Только владелец.",
    responses={
        204: {"description": "Книга удалена"},
        401: {"description": "Не авторизован"},
        403: {"description": "Не владелец книги"},
        404: {"description": "Книга не найдена"},
    }
)
async def delete_book(
    book_id: str = Path(..., description="ID книги"),
    current_user: User = Depends(get_current_user),
):
    existing = await book_service.get_book_by_id(book_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Book not found")
    if existing.user_id != str(current_user.id):
        raise HTTPException(status_code=403, detail="Not your book")
    
    await book_service.soft_delete_book(book_id)
    return None