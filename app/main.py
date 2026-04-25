import os
from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi
from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie

from app.api.router import router as books_router
from app.auth.router import router as auth_router
from app.config import MONGO_URI, MONGO_DB_NAME, MONGO_HOST
from app.models.mongo_book import Book, User, RefreshToken

ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
docs_url = "/docs" if ENVIRONMENT == "development" else None
redoc_url = "/redoc" if ENVIRONMENT == "development" else None

app = FastAPI(
    title="Уголок читателя API",
    description="REST API для управления книгами с MongoDB",
    version="6.0.0",
    docs_url=docs_url,
    redoc_url=redoc_url,
)


@app.on_event("startup")
async def startup_event():
    """Подключается к MongoDB и инициализирует Beanie при старте приложения."""
    # Создаём клиент MongoDB
    client = AsyncIOMotorClient(MONGO_URI)
    
    # Инициализируем Beanie (аналог create_all в SQLAlchemy)
    await init_beanie(
        database=client[MONGO_DB_NAME],
        document_models=[Book, User, RefreshToken],
    )
    print(f"MongoDB подключена: {MONGO_HOST}:27017/{MONGO_DB_NAME}")


# Подключаем роутеры
app.include_router(books_router)
app.include_router(auth_router)


# Кастомная OpenAPI схема с Cookie-авторизацией
def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    openapi_schema = get_openapi(
        title="Уголок читателя API",
        version="6.0.0",
        routes=app.routes,
    )
    openapi_schema["components"]["securitySchemes"] = {
        "cookieAuth": {
            "type": "apiKey",
            "in": "cookie",
            "name": "access_token",
            "description": "JWT access token (устанавливается после /auth/login)"
        }
    }
    app.openapi_schema = openapi_schema
    return app.openapi_schema

app.openapi = custom_openapi

print(f"Environment: {ENVIRONMENT}")
print(f"MongoDB: {MONGO_HOST}:27017/{MONGO_DB_NAME}")