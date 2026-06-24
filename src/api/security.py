from __future__ import annotations

import time
from typing import Callable

from fastapi import Depends, HTTPException, Request, status

from src.settings import settings


def get_api_key(request: Request) -> str:
    key = request.headers.get("x-api-key")
    if not key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing API key in x-api-key header",
        )
    if not settings.admin_api_key:
        return key
    if key == settings.admin_api_key:
        return key
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid API key")


def rate_limit_dependency(limit: int = 60, window_seconds: int = 60) -> Callable:
    def _dep(request: Request, api_key: str = Depends(get_api_key)) -> None:
        from src.utils.cache import RedisCache

        cache = RedisCache()
        key = cache.build_key("ratelimit", f"{api_key}:{int(time.time() // window_seconds)}")
        count = cache.incr(key, 1, ex=window_seconds)
        if count > limit:
            raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Rate limit exceeded")

    return _dep
