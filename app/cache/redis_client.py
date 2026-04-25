"""
Модуль для работы с Redis.
Предоставляет низкоуровневые методы для кеширования:
- get(key) — получить значение по ключу
- set(key, value, ttl) — сохранить значение с TTL
- delete(key) — удалить ключ
- delete_by_pattern(pattern) — удалить все ключи по паттерну
- exists(key) — проверить существование ключа

Все данные сериализуются в JSON перед сохранением.
При недоступности Redis приложение продолжает работать без кеша.
"""

import json
import redis
from app.config import REDIS_HOST, REDIS_PORT, REDIS_PASSWORD, CACHE_TTL_DEFAULT


class RedisClient:
    """Клиент для работы с Redis."""
    
    def __init__(self):
        self._redis = None
        self._available = False
        self._connect()
    
    def _connect(self):
        try:
            # Если пароль пустой — не передаём его (чтобы не отправлять AUTH)
            if REDIS_PASSWORD:
                self._redis = redis.Redis(
                    host=REDIS_HOST,
                    port=REDIS_PORT,
                    password=REDIS_PASSWORD,
                    decode_responses=True,
                    socket_connect_timeout=2,
                    socket_timeout=2,
                )
            else:
                self._redis = redis.Redis(
                    host=REDIS_HOST,
                    port=REDIS_PORT,
                    decode_responses=True,
                    socket_connect_timeout=2,
                    socket_timeout=2,
                )
            self._redis.ping()
            self._available = True
            print(f"Redis подключён: {REDIS_HOST}:{REDIS_PORT}")
        except Exception as e:
            self._available = False
            self._redis = None
            print(f"Redis недоступен ({e}). Приложение работает без кеша.")
    
    @property
    def available(self) -> bool:
        """Проверяет, доступен ли Redis."""
        if not self._available:
            return False
        try:
            self._redis.ping()
            return True
        except Exception:
            self._available = False
            return False
    
    def get(self, key: str) -> dict | list | None:
        """
        Получает значение из кеша по ключу.
        Автоматически десериализует JSON → Python-объект.
        Возвращает None, если ключ не найден или Redis недоступен.
        """
        if not self.available:
            return None
        try:
            value = self._redis.get(key)
            if value is None:
                return None
            return json.loads(value)
        except Exception:
            return None
    
    def set(self, key: str, value: dict | list, ttl: int = None) -> bool:
        """
        Сохраняет значение в кеш с указанным TTL (в секундах).
        Автоматически сериализует Python-объект → JSON.
        Если TTL не указан, используется CACHE_TTL_DEFAULT из конфига.
        """
        if not self.available:
            return False
        try:
            ttl = ttl or CACHE_TTL_DEFAULT
            serialized = json.dumps(value, default=str)  # default=str для datetime
            self._redis.setex(key, ttl, serialized)
            return True
        except Exception:
            return False
    
    def delete(self, key: str) -> bool:
        """Удаляет ключ из кеша."""
        if not self.available:
            return False
        try:
            self._redis.delete(key)
            return True
        except Exception:
            return False
    
    def delete_by_pattern(self, pattern: str) -> bool:
        """
        Удаляет все ключи, соответствующие паттерну.
        Пример: delete_by_pattern("wp:books:list:*") удалит все ключи списков книг.
        Использует SCAN вместо KEYS для безопасности при больших объёмах данных.
        """
        if not self.available:
            return False
        try:
            cursor = 0
            deleted = 0
            while True:
                cursor, keys = self._redis.scan(cursor, match=pattern, count=100)
                if keys:
                    self._redis.delete(*keys)
                    deleted += len(keys)
                if cursor == 0:
                    break
            return True
        except Exception:
            return False
    
    def exists(self, key: str) -> bool:
        """Проверяет, существует ли ключ в кеше."""
        if not self.available:
            return False
        try:
            return bool(self._redis.exists(key))
        except Exception:
            return False
    
    def keys(self, pattern: str = "*") -> list:
        """Возвращает список ключей по паттерну (только для отладки!)."""
        if not self.available:
            return []
        try:
            return self._redis.keys(pattern)
        except Exception:
            return []


# Глобальный экземпляр клиента Redis
redis_client = RedisClient()