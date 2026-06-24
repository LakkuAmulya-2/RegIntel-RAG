from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

import boto3

from src.settings import settings

logger = logging.getLogger(__name__)


def upload_to_s3(local_path: Path, key: Optional[str] = None) -> str | None:
    if not settings.s3_bucket:
        return None
    object_key = key or local_path.name
    client = boto3.client("s3", region_name=settings.s3_region)
    client.upload_file(str(local_path), settings.s3_bucket, object_key)
    uri = f"s3://{settings.s3_bucket}/{object_key}"
    logger.info("Uploaded %s to %s", local_path, uri)
    return uri
