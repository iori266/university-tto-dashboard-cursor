"""HTTP fetch with polite rate limiting."""

from __future__ import annotations

import time
from typing import Optional

import httpx

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}

_last_request_at = 0.0
MIN_INTERVAL_SEC = 1.2


def fetch_html(url: str, timeout: float = 25.0) -> Optional[str]:
    global _last_request_at
    elapsed = time.monotonic() - _last_request_at
    if elapsed < MIN_INTERVAL_SEC:
        time.sleep(MIN_INTERVAL_SEC - elapsed)

    try:
        with httpx.Client(
            headers=DEFAULT_HEADERS,
            follow_redirects=True,
            timeout=timeout,
            verify=True,
        ) as client:
            resp = client.get(url)
            _last_request_at = time.monotonic()
            if resp.status_code != 200:
                return None
            resp.encoding = resp.encoding or "utf-8"
            return resp.text
    except (httpx.HTTPError, UnicodeDecodeError):
        _last_request_at = time.monotonic()
        return None
