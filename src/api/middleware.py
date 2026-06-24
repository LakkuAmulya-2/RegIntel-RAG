from __future__ import annotations

import logging
from typing import Callable

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

from src.utils.database import AuditLog, SessionLocal
from src.utils.logging import new_request_id, request_id_var

logger = logging.getLogger(__name__)


class RequestIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable):
        request_id = request.headers.get("x-request-id") or new_request_id()
        token = request_id_var.set(request_id)
        request.state.request_id = request_id
        try:
            response = await call_next(request)
            response.headers["x-request-id"] = request_id
            return response
        finally:
            request_id_var.reset(token)


class AuditMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable):
        client_ip = request.client.host if request.client else "unknown"
        user_agent = request.headers.get("user-agent", "")
        path = request.url.path
        method = request.method
        request_id = getattr(request.state, "request_id", None)
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        finally:
            try:
                with SessionLocal() as db:
                    db.add(
                        AuditLog(
                            request_id=request_id,
                            path=path,
                            method=method,
                            status_code=status,
                            client_ip=client_ip,
                            user_agent=user_agent,
                            details={
                                "query_params": dict(request.query_params),
                            },
                        )
                    )
                    db.commit()
            except Exception as err:  # pragma: no cover
                logger.exception("Failed to write audit log: %s", err)
