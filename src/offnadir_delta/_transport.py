"""Transport-layer helpers shared by the sync and async clients.

These are pure functions (no I/O) so the two client implementations stay thin
and behave identically. The clients own the actual httpx request loop.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Optional, Sequence

import httpx

from ._version import __version__
from .errors import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    error_from_response,
)

USER_AGENT = f"offnadir-delta-python/{__version__}"

# Idempotent statuses worth retrying (server-side transient / throttling).
_RETRY_STATUSES = frozenset({429, 500, 502, 503, 504})


def build_headers(api_key: str, extra: Optional[Mapping[str, str]] = None) -> dict[str, str]:
    headers = {
        "Authorization": f"Bearer {api_key}",
        "X-API-Key": api_key,
        "Accept": "application/json",
        "User-Agent": USER_AGENT,
    }
    if extra:
        headers.update({k: v for k, v in extra.items() if v is not None})
    return headers


def encode_params(params: Optional[Mapping[str, Any]]) -> dict[str, str]:
    """Flatten SDK-friendly params into the query-string shape the API expects.

    - ``None`` values are dropped.
    - Sequences (bbox, categories, ...) become comma-joined strings.
    - Booleans become ``"true"``/``"false"``.
    """
    out: dict[str, str] = {}
    if not params:
        return out
    for key, value in params.items():
        if value is None:
            continue
        if isinstance(value, bool):
            out[key] = "true" if value else "false"
        elif isinstance(value, (list, tuple)):
            out[key] = ",".join(str(v) for v in value)
        else:
            out[key] = str(value)
    return out


@dataclass(frozen=True)
class RateLimit:
    """Snapshot of the server's rate-limit headers on the last response."""

    limit: Optional[int] = None
    remaining: Optional[int] = None
    reset: Optional[int] = None

    @classmethod
    def from_headers(cls, headers: Mapping[str, str]) -> "RateLimit":
        def _int(name: str) -> Optional[int]:
            raw = headers.get(name)
            try:
                return int(raw) if raw is not None else None
            except (TypeError, ValueError):
                return None

        return cls(
            limit=_int("x-ratelimit-limit"),
            remaining=_int("x-ratelimit-remaining"),
            reset=_int("x-ratelimit-reset"),
        )


def _retry_after_seconds(response: httpx.Response) -> Optional[float]:
    raw = response.headers.get("retry-after")
    if raw is None:
        return None
    try:
        return float(raw)
    except (TypeError, ValueError):
        return None


def parse_response(response: httpx.Response) -> dict[str, Any]:
    """Return the decoded JSON body on success, or raise a mapped SDK error."""
    if response.is_success:
        if not response.content:
            return {}
        try:
            data = response.json()
        except ValueError as exc:  # pragma: no cover - defensive
            raise APIStatusError(
                "Malformed JSON in a successful response",
                status_code=response.status_code,
            ) from exc
        return data if isinstance(data, dict) else {"data": data}

    body: Optional[dict[str, Any]]
    try:
        parsed = response.json()
        body = parsed if isinstance(parsed, dict) else {"error": str(parsed)}
    except ValueError:
        body = {"error": response.text or f"HTTP {response.status_code}"}

    raise error_from_response(
        response.status_code,
        body,
        retry_after=_retry_after_seconds(response),
    )


def should_retry(status_code: int, attempt: int, max_retries: int) -> bool:
    return attempt < max_retries and status_code in _RETRY_STATUSES


def retry_delay(response: httpx.Response, attempt: int) -> float:
    """Backoff before the next attempt, honoring ``Retry-After`` when present."""
    hint = _retry_after_seconds(response)
    if hint is not None:
        return max(0.0, hint)
    # Exponential backoff: 0.5s, 1s, 2s, ... capped at 8s.
    return min(8.0, 0.5 * (2.0**attempt))


def wrap_transport_error(exc: httpx.HTTPError) -> APIConnectionError:
    if isinstance(exc, httpx.TimeoutException):
        return APITimeoutError(cause=exc)
    return APIConnectionError(str(exc) or "Connection error", cause=exc)


def normalize_bbox(bbox: Optional[Sequence[float]]) -> Optional[list[float]]:
    if bbox is None:
        return None
    values = list(bbox)
    if len(values) != 4:
        raise ValueError("bbox must be [min_lon, min_lat, max_lon, max_lat]")
    return [float(v) for v in values]
