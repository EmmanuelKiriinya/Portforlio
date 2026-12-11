"""Tell the Next.js frontend to drop its cached pages after an admin write.

Public pages are ISR-cached on Vercel (revalidate = 300), so without this an
edit in /admin takes up to five minutes and two page loads to appear. The
frontend exposes POST /api/revalidate, guarded by a shared secret; we call it
in a background thread so a slow or unreachable frontend never delays or fails
the admin request itself.
"""

import logging
import threading
import urllib.error
import urllib.request

from app.config import settings

logger = logging.getLogger("portfolio.revalidate")


def _post() -> None:
    req = urllib.request.Request(
        settings.FRONTEND_REVALIDATE_URL,
        method="POST",
        headers={"x-revalidate-secret": settings.REVALIDATE_SECRET},
        data=b"",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            logger.info("Frontend revalidated (%s)", resp.status)
    except (urllib.error.URLError, TimeoutError) as exc:
        logger.warning("Frontend revalidation failed: %s", exc)


def trigger_revalidate() -> None:
    """Fire-and-forget. A no-op unless both URL and secret are configured."""
    if not (settings.FRONTEND_REVALIDATE_URL and settings.REVALIDATE_SECRET):
        return
    threading.Thread(target=_post, daemon=True).start()
