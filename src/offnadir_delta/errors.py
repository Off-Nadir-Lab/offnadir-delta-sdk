"""Exception hierarchy for the Off-Nadir Delta SDK.

Every error raised by an API call is (a subclass of) :class:`OffnadirError`. The
server returns a uniform JSON body ``{"error", "code", "requestId"}`` on failure;
these fields are surfaced on the exception so callers can branch on ``.code`` or
log ``.request_id`` for support.
"""

from __future__ import annotations

from typing import Any, Mapping, Optional

__all__ = [
    "OffnadirError",
    "APIConnectionError",
    "APITimeoutError",
    "APIStatusError",
    "AuthenticationError",
    "PermissionDeniedError",
    "InvalidRequestError",
    "NotFoundError",
    "InsufficientTokensError",
    "RateLimitError",
    "APIError",
    "error_from_response",
]


class OffnadirError(Exception):
    """Base class for every error raised by this SDK."""


class APIConnectionError(OffnadirError):
    """The request never reached the API (DNS, TLS, connection reset, ...)."""

    def __init__(self, message: str = "Connection error", *, cause: Optional[BaseException] = None):
        super().__init__(message)
        self.__cause__ = cause


class APITimeoutError(APIConnectionError):
    """The request timed out before a response was received."""

    def __init__(
        self, message: str = "Request timed out", *, cause: Optional[BaseException] = None
    ):
        super().__init__(message, cause=cause)


class APIStatusError(OffnadirError):
    """Base class for errors carrying an HTTP status and the server error body."""

    #: Overridden by subclasses that map to a fixed status code.
    status_code: Optional[int] = None

    def __init__(
        self,
        message: str,
        *,
        status_code: int,
        code: Optional[str] = None,
        request_id: Optional[str] = None,
        details: Any = None,
        body: Optional[Mapping[str, Any]] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        #: Machine-readable error code, e.g. ``"insufficient_tokens"``.
        self.code = code
        #: Server-generated request id (``req_...``) — quote this in bug reports.
        self.request_id = request_id
        #: Extra diagnostic payload (only populated by the API in development).
        self.details = details
        #: The raw parsed JSON error body, if any.
        self.body = body

    def __str__(self) -> str:  # pragma: no cover - cosmetic
        parts = [self.message]
        if self.code:
            parts.append(f"code={self.code}")
        if self.request_id:
            parts.append(f"request_id={self.request_id}")
        return " ".join([parts[0]] + [f"({', '.join(parts[1:])})"]) if len(parts) > 1 else parts[0]


class AuthenticationError(APIStatusError):
    """401 — the API key is missing, malformed, or revoked."""


class PermissionDeniedError(APIStatusError):
    """403 — the key's plan lacks access (e.g. LLM tools require the Pro plan)."""


class InvalidRequestError(APIStatusError):
    """400 — invalid parameters (bad bbox, unknown category, ...)."""


class NotFoundError(APIStatusError):
    """404 — the requested resource does not exist."""


class InsufficientTokensError(APIStatusError):
    """402 — the account does not have enough tokens for this metered request."""

    def __init__(self, message: str, **kwargs: Any) -> None:
        super().__init__(message, **kwargs)
        details = self.details if isinstance(self.details, Mapping) else {}
        #: Tokens the request would cost (``None`` unless the API disclosed it).
        self.required: Optional[int] = details.get("required")
        #: Tokens currently available.
        self.available: Optional[int] = details.get("available")
        #: ``required - available`` when disclosed.
        self.shortage: Optional[int] = details.get("shortage")


class RateLimitError(APIStatusError):
    """429 — too many requests. See :attr:`retry_after` for the server's hint."""

    def __init__(self, message: str, *, retry_after: Optional[float] = None, **kwargs: Any) -> None:
        super().__init__(message, **kwargs)
        #: Seconds to wait before retrying, from the ``Retry-After`` header.
        self.retry_after = retry_after


class APIError(APIStatusError):
    """5xx — an unexpected server-side error."""


# Map the machine-readable ``code`` string (preferred) then HTTP status to a class.
_CODE_MAP: dict[str, type[APIStatusError]] = {
    "unauthorized": AuthenticationError,
    "forbidden": PermissionDeniedError,
    "invalid_input": InvalidRequestError,
    "invalid_parameters": InvalidRequestError,
    "not_found": NotFoundError,
    "insufficient_tokens": InsufficientTokensError,
    "rate_limit_exceeded": RateLimitError,
}

_STATUS_MAP: dict[int, type[APIStatusError]] = {
    400: InvalidRequestError,
    401: AuthenticationError,
    402: InsufficientTokensError,
    403: PermissionDeniedError,
    404: NotFoundError,
    429: RateLimitError,
}


def error_from_response(
    status_code: int,
    body: Optional[Mapping[str, Any]],
    *,
    retry_after: Optional[float] = None,
) -> APIStatusError:
    """Build the most specific exception for an HTTP error response."""
    body = body or {}
    code = body.get("code")
    message = body.get("error") or body.get("message") or f"HTTP {status_code}"
    request_id = body.get("requestId") or body.get("request_id")
    details = body.get("details")

    cls: type[APIStatusError]
    if isinstance(code, str) and code.lower() in _CODE_MAP:
        cls = _CODE_MAP[code.lower()]
    elif status_code in _STATUS_MAP:
        cls = _STATUS_MAP[status_code]
    elif status_code >= 500:
        cls = APIError
    else:
        cls = APIStatusError

    kwargs: dict[str, Any] = dict(
        status_code=status_code,
        code=code if isinstance(code, str) else None,
        request_id=request_id if isinstance(request_id, str) else None,
        details=details,
        body=body,
    )
    if cls is RateLimitError:
        return RateLimitError(message, retry_after=retry_after, **kwargs)
    return cls(message, **kwargs)
