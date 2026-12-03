"""Minimal JSON-over-HTTPS client: timeouts, per-host pacing, bounded retries. Read-only (GET/POST queries)."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from decimal import Decimal
from typing import Any
from urllib.parse import urlsplit

from autotrade.core.errors import AutotradeError

USER_AGENT = "autotrade-12/0.1"
RETRY_STATUSES = frozenset({429, 500, 502, 503, 504})


class ProviderError(AutotradeError):
    pass


@dataclass(frozen=True)
class Response:
    url: str
    status: int
    body: bytes
    data: Any
    requested_at_ms: int
    received_at_ms: int


def _now_ms() -> int:
    return time.time_ns() // 1_000_000


class HttpClient:
    def __init__(self, min_interval_s: dict[str, float], timeout_s: float = 10.0, max_retries: int = 3) -> None:
        self._min = min_interval_s
        self._last: dict[str, float] = {}
        self._timeout = timeout_s
        self._retries = max_retries

    def _pace(self, host: str) -> None:
        gap = self._min.get(host, 1.0)
        wait = self._last.get(host, 0.0) + gap - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        self._last[host] = time.monotonic()

    def request_json(self, url: str, payload: Any | None = None) -> Response:
        parts = urlsplit(url)
        if parts.scheme != "https" or not parts.hostname:
            raise ProviderError(f"https only: {url}")
        body = None if payload is None else json.dumps(payload).encode()
        headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
        if body is not None:
            headers["Content-Type"] = "application/json"
        last_err = ""
        for attempt in range(self._retries + 1):
            self._pace(parts.hostname)
            req = urllib.request.Request(url, data=body, headers=headers, method="POST" if body else "GET")  # noqa: S310
            requested = _now_ms()
            try:
                with urllib.request.urlopen(req, timeout=self._timeout) as r:  # noqa: S310 (https enforced above)
                    raw = r.read()
                    status = r.status
            except urllib.error.HTTPError as e:
                status, raw = e.code, e.read()
                if status in RETRY_STATUSES and attempt < self._retries:
                    time.sleep(min(30.0, 2.0**attempt))
                    last_err = f"HTTP {status}"
                    continue
                raise ProviderError(f"HTTP {status} from {parts.hostname}") from e
            except (urllib.error.URLError, TimeoutError, OSError) as e:
                last_err = str(e)
                if attempt < self._retries:
                    time.sleep(min(30.0, 2.0**attempt))
                    continue
                raise ProviderError(f"network error {parts.hostname}: {e}") from e
            received = _now_ms()
            try:
                data = json.loads(raw, parse_float=Decimal)
            except ValueError as e:
                raise ProviderError(f"invalid JSON from {parts.hostname}") from e
            return Response(url, status, raw, data, requested, received)
        raise ProviderError(f"retries exhausted for {parts.hostname}: {last_err}")
