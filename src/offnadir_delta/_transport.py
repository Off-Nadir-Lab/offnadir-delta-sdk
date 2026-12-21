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


#: Longest ``Retry-After`` the client waits out by itself. A plan's daily API allowance answers 429 with
#: the seconds until the next UTC day — sleeping through that would hang the caller for hours, so a
#: longer hint raises :class:`RateLimitError` (with ``retry_after`` and ``denial``) instead.
MAX_RETRY_AFTER_SECONDS = 60.0


def should_retry(
    status_code: int, attempt: int, max_retries: int, response: Optional[httpx.Response] = None
) -> bool:
    if attempt >= max_retries or status_code not in _RETRY_STATUSES:
        return False
    if status_code == 429 and response is not None:
        hint = _retry_after_seconds(response)
        if hint is not None and hint > MAX_RETRY_AFTER_SECONDS:
            return False
    return True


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


#: Conditions a pass-prediction point can carry besides ``id``/``lat``/``lon``.
PASS_POINT_CONDITIONS = (
    "deadline",
    "deadline_type",
    "incidence_min",
    "incidence_max",
    "sun_elevation_min",
    "satellites",
)


def points_param(points: Any, conditions: Sequence[str] = ()) -> Optional[str]:
    """``[{"id": "Q-08", "lat": -2.19, "lon": -79.88}, (-0.74, -90.31)]`` → ``"Q-08:-2.19,-79.88;-0.74,-90.31"``.

    Each point is a mapping with ``lat``/``lon`` (and an optional ``id``) or a ``(lat, lon)`` pair. A string
    already in that form is sent as-is (the MCP ``full_records`` hand-off writes it that way). The server checks
    the values and names a malformed point in its 400. Shared by ``points`` (passes) and ``event_points`` (imagery).
    ``conditions`` names the keys sent after a point as ``|key=value`` (passes only); other keys are not sent.
    """
    if points is None:
        return None
    if isinstance(points, str):
        return points
    parts = []
    for p in points:
        if isinstance(p, dict):
            pid = p.get("id")
            coords = f"{p.get('lat')},{p.get('lon')}"
            entry = f"{pid}:{coords}" if pid not in (None, "") else coords
            for key in conditions:
                value = p.get(key)
                if value is None:
                    continue
                if isinstance(value, (list, tuple)):
                    value = ",".join(str(v) for v in value)
                elif hasattr(value, "isoformat"):
                    value = value.isoformat()
                entry += f"|{key}={value}"
            parts.append(entry)
        else:
            lat, lon = p
            parts.append(f"{lat},{lon}")
    return ";".join(parts)
