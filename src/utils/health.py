from __future__ import annotations

from typing import Any

from src.utils.cache import RedisCache
from src.utils.database import check_database


def check_health(retrieval_repository: Any | None, cache: RedisCache | None) -> dict[str, str]:
    database_ok = check_database()
    redis_ok = cache.is_operational() if cache is not None else False
    chroma_ok = False
    if retrieval_repository is not None:
        try:
            chroma_ok = retrieval_repository.vector_count() >= 0
        except Exception:
            chroma_ok = False

    components = {
        "database": "available" if database_ok else "unavailable",
        "redis": "available" if redis_ok else "unavailable",
        "chroma_store": "available" if chroma_ok else "unavailable",
    }
    overall = "healthy" if all(v == "available" for v in components.values()) else "degraded"
    if not database_ok:
        overall = "unhealthy"
    return {"status": overall, **components}
