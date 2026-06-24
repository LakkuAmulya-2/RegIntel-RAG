from __future__ import annotations

import logging
from pathlib import Path
from typing import Tuple

from src.settings import settings

logger = logging.getLogger(__name__)


def scan_file(path: Path) -> Tuple[bool, str]:
    """Scan a file with ClamAV via pyclamd if available."""
    try:
        import pyclamd

        cd = pyclamd.ClamdAgnostic()
        if not cd.ping():
            if settings.virus_scan_fail_closed or settings.app_env.lower() == "production":
                return False, "clamd-unavailable"
            logger.warning("ClamAV daemon not available; skipping scan")
            return True, "clamd-unavailable"
        result = cd.scan_file(str(path))
        if not result:
            return True, "clean"
        return False, str(result)
    except Exception as exc:
        if settings.virus_scan_fail_closed or settings.app_env.lower() == "production":
            return False, f"scanner-error: {exc}"
        logger.warning("pyclamd not available or scan failed: %s", exc)
        return True, "scanner-unavailable"
