from __future__ import annotations

import os

os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("GROQ_API_KEY", "test-groq-key")
os.environ.setdefault("GEMINI_API_KEY", "test-gemini-key")
os.environ.setdefault("LANGFUSE_PUBLIC_KEY", "test-langfuse-public")
os.environ.setdefault("LANGFUSE_SECRET_KEY", "test-langfuse-secret")
os.environ.setdefault("ADMIN_API_KEY", "test-admin-key")
os.environ.setdefault("DATABASE_URL", "sqlite:///./test_regintel.db")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/15")
os.environ.setdefault("VIRUS_SCAN_FAIL_CLOSED", "false")

import pytest
