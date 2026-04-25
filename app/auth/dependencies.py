"""
Зависимости FastAPI: получение БД и текущего пользователя.
"""

import jwt
from fastapi import Request, HTTPException
from app.config import JWT_ACCESS_SECRET, ALGORITHM
from app.auth.services import get_user_by_id, is_access_token_valid_in_redis
from app.models.mongo_book import User


async def get_current_user(request: Request) -> User:
    """Извлекает текущего пользователя из HttpOnly cookie с access-токеном."""
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")

    try:
        payload = jwt.decode(token, JWT_ACCESS_SECRET, algorithms=[ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

    if payload.get("type") != "access":
        raise HTTPException(status_code=401, detail="Invalid token type")

    user_id = payload.get("sub")
    jti = payload.get("jti")
    
    # Проверяем, не отозван ли токен в Redis
    if jti and not is_access_token_valid_in_redis(user_id, jti):
        raise HTTPException(status_code=401, detail="Token revoked (logged out)")
    
    user = await get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    return user