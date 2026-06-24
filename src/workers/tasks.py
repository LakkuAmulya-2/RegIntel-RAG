from __future__ import annotations

import json
import uuid
from typing import Any, Dict, Optional

from redis import Redis

from src.settings import settings


def _redis() -> Redis:
    return Redis.from_url(settings.redis_url, decode_responses=True)


async def submit_query_job(query: str) -> str:
    job_id = str(uuid.uuid4())
    key = f"regintel:job:{job_id}"
    _redis().set(key, json.dumps({"job_id": job_id, "status": "queued"}), ex=3600)
    try:
        from arq import create_pool
        from arq.connections import RedisSettings

        pool = await create_pool(RedisSettings.from_dsn(settings.redis_url))
        await pool.enqueue_job("run_query_task", query, job_id, _job_id=job_id)
        await pool.close()
    except Exception as exc:
        _redis().set(
            key,
            json.dumps({"job_id": job_id, "status": "failed", "error": str(exc)}),
            ex=3600,
        )
    return job_id


async def get_job_status(job_id: str) -> Optional[Dict[str, Any]]:
    raw = _redis().get(f"regintel:job:{job_id}")
    if not raw:
        return None
    return json.loads(raw)


async def run_query_task(ctx: dict, query: str, job_id: str) -> dict:
    from src.api.app import _process_query

    status_key = f"regintel:job:{job_id}"
    redis = ctx["redis"]
    await redis.set(status_key, json.dumps({"job_id": job_id, "status": "running"}), ex=3600)
    try:
        result = _process_query(query)
        payload = {
            "job_id": job_id,
            "status": "completed",
            "result": result.model_dump(),
        }
        await redis.set(status_key, json.dumps(payload), ex=3600)
        return payload
    except Exception as exc:
        payload = {"job_id": job_id, "status": "failed", "error": str(exc)}
        await redis.set(status_key, json.dumps(payload), ex=3600)
        return payload


class WorkerSettings:
    functions = [run_query_task]
    redis_settings = __import__("arq.connections", fromlist=["RedisSettings"]).RedisSettings.from_dsn(settings.redis_url)
