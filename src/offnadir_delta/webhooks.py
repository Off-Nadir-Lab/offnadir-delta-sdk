"""Verify signed webhook deliveries from Off-Nadir Delta.

A webhook channel (``notifications.channel.connect_webhook``) receives each watch notification
as a JSON ``POST`` with::

    X-Delta-Signature: t=<unix seconds>,v1=<hex HMAC-SHA256(signing_secret, "<t>.<raw body>")>
    X-Delta-Event: watch.notification | test
    X-Delta-Delivery-Id: <unique per POST>

Verify against the **raw request body** (the bytes as received, before any JSON parsing —
re-serialising changes them), and reject an old ``t`` so a captured request cannot be sent again
later.

Example (any framework; the body must be the raw bytes)::

    from offnadir_delta import WebhookSignatureError, verify_webhook

    try:
        event = verify_webhook(raw_body, headers["X-Delta-Signature"], secret)
    except WebhookSignatureError:
        return 400
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from typing import Any, Dict, Optional, Union

from .errors import WebhookSignatureError

SIGNATURE_HEADER = "X-Delta-Signature"
EVENT_HEADER = "X-Delta-Event"
DELIVERY_HEADER = "X-Delta-Delivery-Id"

#: How far ``t`` may be from the receiver's clock, in seconds, before the delivery is refused.
DEFAULT_TOLERANCE_SECONDS = 300


def compute_signature(secret: str, timestamp: int, payload: Union[bytes, str]) -> str:
    """The ``v1`` value for a body: hex HMAC-SHA256(secret, "<timestamp>.<body>")."""
    body = payload.encode("utf-8") if isinstance(payload, str) else payload
    message = str(int(timestamp)).encode("ascii") + b"." + body
    return hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()


def _parse_header(header: str) -> "tuple[int, list[str]]":
    timestamp: Optional[int] = None
    signatures: "list[str]" = []
    for part in header.split(","):
        key, sep, value = part.strip().partition("=")
        if not sep:
            continue
        if key == "t":
            try:
                timestamp = int(value)
            except ValueError as exc:
                raise WebhookSignatureError("X-Delta-Signature has a non-numeric t") from exc
        elif key == "v1" and value:
            signatures.append(value)
    if timestamp is None or not signatures:
        raise WebhookSignatureError("X-Delta-Signature must carry t=<unix seconds> and v1=<hex>")
    return timestamp, signatures


def verify_webhook(
    payload: Union[bytes, str],
    signature_header: Optional[str],
    secret: str,
    *,
    tolerance: int = DEFAULT_TOLERANCE_SECONDS,
    now: Optional[float] = None,
) -> Dict[str, Any]:
    """Check a delivery's signature and timestamp, then return the parsed JSON body.

    Args:
        payload: the raw request body, exactly as received.
        signature_header: the value of ``X-Delta-Signature``.
        secret: the ``signing_secret`` returned by ``connect_webhook``.
        tolerance: maximum distance in seconds between ``t`` and ``now``; ``0`` disables the
            check.
        now: the current Unix time (defaults to ``time.time()``; for tests).

    Raises:
        WebhookSignatureError: the header is missing or malformed, no ``v1`` matches, ``t`` is
            outside the tolerance, or the verified body is not JSON.
    """
    if not secret:
        raise WebhookSignatureError("A signing secret is required")
    if not signature_header:
        raise WebhookSignatureError("The X-Delta-Signature header is missing")
    timestamp, signatures = _parse_header(signature_header)
    expected = compute_signature(secret, timestamp, payload)
    if not any(hmac.compare_digest(expected, s) for s in signatures):
        raise WebhookSignatureError("The signature does not match the body")
    if tolerance > 0:
        current = time.time() if now is None else now
        if abs(current - timestamp) > tolerance:
            raise WebhookSignatureError(
                f"The signature timestamp is more than {tolerance} seconds away from now"
            )
    body = payload.decode("utf-8") if isinstance(payload, bytes) else payload
    try:
        parsed = json.loads(body)
    except ValueError as exc:
        raise WebhookSignatureError("The verified body is not JSON") from exc
    if not isinstance(parsed, dict):
        raise WebhookSignatureError("The verified body is not a JSON object")
    return parsed
