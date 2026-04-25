from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple
import uuid
import bcrypt
import jwt
import httpx

from app.config import (
    JWT_ACCESS_SECRET,
    JWT_REFRESH_SECRET,
    JWT_ACCESS_EXPIRATION_MINUTES,
    JWT_REFRESH_EXPIRATION_DAYS,
    ALGORITHM,
    YANDEX_CLIENT_ID,
    YANDEX_CLIENT_SECRET,
    YANDEX_REDIRECT_URI,
)
from app.models.mongo_book import User, RefreshToken
from app.cache.redis_client import redis_client


# ========== Хеширование паролей ==========

def hash_password(password: str) -> str:
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))


# ========== JWT токены ==========

def create_access_token(user_id: str) -> Tuple[str, str]:
    jti = str(uuid.uuid4())
    expire = datetime.now(timezone.utc) + timedelta(minutes=JWT_ACCESS_EXPIRATION_MINUTES)
    payload = {
        "sub": user_id,
        "type": "access",
        "jti": jti,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
    }
    token = jwt.encode(payload, JWT_ACCESS_SECRET, algorithm=ALGORITHM)
    return token, jti


def create_refresh_token(user_id: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(days=JWT_REFRESH_EXPIRATION_DAYS)
    payload = {
        "sub": user_id,
        "type": "refresh",
        "exp": expire,
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, JWT_REFRESH_SECRET, algorithm=ALGORITHM)


def decode_refresh_token(token: str) -> Optional[dict]:
    try:
        payload = jwt.decode(token, JWT_REFRESH_SECRET, algorithms=[ALGORITHM])
        if payload.get("type") != "refresh":
            return None
        return payload
    except (jwt.ExpiredSignatureError, jwt.InvalidTokenError):
        return None


# ========== Хеширование токенов ==========

def hash_token(token: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(token.encode("utf-8"), salt).decode("utf-8")


# ========== Redis (JTI) ==========

def save_access_token_to_redis(user_id: str, jti: str, ttl_minutes: int = None):
    if ttl_minutes is None:
        ttl_minutes = JWT_ACCESS_EXPIRATION_MINUTES
    key = f"wp:auth:user:{user_id}:access:{jti}"
    redis_client.set(key, {"status": "valid", "user_id": user_id}, ttl_minutes * 60)


def is_access_token_valid_in_redis(user_id: str, jti: str) -> bool:
    if not redis_client.available:
        return True
    key = f"wp:auth:user:{user_id}:access:{jti}"
    return redis_client.exists(key)


def revoke_access_token_in_redis(user_id: str, jti: str):
    key = f"wp:auth:user:{user_id}:access:{jti}"
    redis_client.delete(key)


def revoke_all_access_tokens_in_redis(user_id: str):
    redis_client.delete_by_pattern(f"wp:auth:user:{user_id}:access:*")


# ========== Пользователи (MongoDB) ==========

async def register_user(user_data) -> User:
    existing = await User.find_one({"email": user_data.email, "is_deleted": False})
    if existing:
        raise ValueError("User with this email already exists")
    user = User(
        email=user_data.email,
        hashed_password=hash_password(user_data.password),
        display_name=user_data.display_name,
    )
    await user.insert()
    # Конвертируем ObjectId в строку для Pydantic
    user.id = str(user.id)
    return user


async def authenticate_user(email: str, password: str) -> Optional[User]:
    user = await User.find_one({"email": email, "is_deleted": False})
    if not user or not user.hashed_password:
        return None
    if not verify_password(password, user.hashed_password):
        return None
    if user:
        user.id = str(user.id)
    return user


async def get_user_by_id(user_id: str) -> Optional[User]:
    from bson import ObjectId
    try:
        obj_id = ObjectId(user_id)
        user = await User.find_one({"_id": obj_id, "is_deleted": False})
        if user:
            user.id = str(user.id)
        return user
    except Exception:
        return None


# ========== Refresh токены (MongoDB) ==========

async def save_refresh_token(user_id: str, token: str) -> RefreshToken:
    expires_at = datetime.now(timezone.utc) + timedelta(days=JWT_REFRESH_EXPIRATION_DAYS)
    rt = RefreshToken(
        user_id=user_id,
        token_hash=hash_token(token),
        expires_at=expires_at,
    )
    await rt.insert()
    return rt


async def revoke_refresh_token(token_hash: str) -> bool:
    token = await RefreshToken.find_one({"token_hash": token_hash, "is_revoked": False})
    if token:
        token.is_revoked = True
        await token.save()
        return True
    return False


async def revoke_all_user_tokens(user_id: str) -> None:
    tokens = await RefreshToken.find({"user_id": user_id, "is_revoked": False}).to_list()
    for token in tokens:
        token.is_revoked = True
        await token.save()


# ========== OAuth Яндекс ==========

async def get_yandex_user_info(code: str) -> Optional[dict]:
    async with httpx.AsyncClient() as client:
        token_response = await client.post(
            "https://oauth.yandex.ru/token",
            data={
                "grant_type": "authorization_code",
                "code": code,
                "client_id": YANDEX_CLIENT_ID,
                "client_secret": YANDEX_CLIENT_SECRET,
                "redirect_uri": YANDEX_REDIRECT_URI,
            },
        )
        if token_response.status_code != 200:
            return None
        token_data = token_response.json()
        access_token = token_data.get("access_token")
        if not access_token:
            return None
        user_response = await client.get(
            "https://login.yandex.ru/info",
            headers={"Authorization": f"OAuth {access_token}"},
        )
        if user_response.status_code != 200:
            return None
        return user_response.json()


async def find_or_create_yandex_user(yandex_id: str, email: str, display_name: str) -> User:
    user = await User.find_one({"yandex_id": yandex_id})
    if not user:
        user = User(
            yandex_id=yandex_id,
            email=email,
            display_name=display_name,
            hashed_password="",
        )
        await user.insert()
    
    # Конвертируем ObjectId в строку перед возвратом
    user.id = str(user.id)
    return user