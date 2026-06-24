from __future__ import annotations

import json
from typing import Dict
from redis import Redis
from redis.exceptions import RedisError

from src.settings import settings


class RedisCache:
    CORPUS_VERSION_KEY = "regintel:corpus:version"

    def __init__(self) -> None:
        self._memory: Dict[str, str] = {}
        self._available = False
        self._client: Redis | None = None
        try:
            self._client = Redis.from_url(settings.redis_url, decode_responses=True)
            self._available = bool(self._client.ping())
        except RedisError:
            self._available = False

    def ping(self) -> bool:
        if self._available and self._client is not None:
            try:
                return bool(self._client.ping())
            except RedisError:
                return False
        return True

    def is_operational(self) -> bool:
        return self.ping()

    def get(self, key: str) -> str | None:
        if self._available and self._client is not None:
            try:
                return self._client.get(key)
            except RedisError:
                pass
        return self._memory.get(key)

    def set(self, key: str, value: str, ex: int | None = 3600) -> None:
        if self._available and self._client is not None:
            try:
                self._client.set(key, value, ex=ex)
                return
            except RedisError:
                pass
        self._memory[key] = value

    def build_key(self, prefix: str, identifier: str) -> str:
        return f"regintel:{prefix}:{identifier}"

    def incr(self, key: str, amount: int = 1, ex: int | None = None) -> int:
        if self._available and self._client is not None:
            try:
                value = self._client.incrby(key, amount)
                if ex is not None:
                    self._client.expire(key, ex)
                return int(value)
            except RedisError:
                pass
        current = int(self._memory.get(key, "0")) + amount
        self._memory[key] = str(current)
        return current

    def get_corpus_version(self) -> int:
        value = self.get(self.CORPUS_VERSION_KEY)
        return int(value or 0)

    def bump_corpus_version(self) -> int:
        if self._available and self._client is not None:
            try:
                return int(self._client.incr(self.CORPUS_VERSION_KEY))
            except RedisError:
                pass
        current = self.get_corpus_version() + 1
        self.set(self.CORPUS_VERSION_KEY, str(current))
        return current

    def build_query_cache_key(self, query: str) -> str:
        import hashlib

        corpus_version = self.get_corpus_version()
        digest = hashlib.sha256(f"{corpus_version}:{query}".encode()).hexdigest()
        return self.build_key("query", digest)
