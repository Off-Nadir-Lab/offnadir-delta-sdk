"""Intelligence resource: AI assessment and the analyst agent (Pro plan).

These endpoints require a plan with LLM access (``canUseExternalApiLlm``); a
non-Pro key gets a :class:`~offnadir_delta.errors.PermissionDeniedError` (403).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional, Sequence

from .._transport import normalize_bbox
from ..models import AnalystBrief, Assessment

if TYPE_CHECKING:
    from ..client import AsyncClient, Client

_ASSESS = "/api/v1/assess"
_ANALYST = "/api/v1/analyst"


class IntelligenceResource:
    def __init__(self, client: "Client") -> None:
        self._client = client

    def assess(self, event_id: int, *, kind: str = "quick") -> Assessment:
        """Assess a signal with AI (metered: 5 quick / 15 deep tokens).

        Results are cached per (account, event, kind): re-assessing the same
        event returns the cached analysis with no additional charge.
        """
        body: dict[str, Any] = {"eventId": event_id, "kind": kind}
        data = self._client._request("POST", _ASSESS, json=body)
        return Assessment.model_validate(data)

    def analyst(
        self, question: str, *, bbox: Optional[Sequence[float]] = None
    ) -> AnalystBrief:
        """Ask the analyst agent a free-form question (metered 5-45 tokens).

        This endpoint is **not idempotent** and is never retried automatically —
        a repeated call is charged again. Keep questions to <= 500 characters.
        """
        body: dict[str, Any] = {"question": question}
        normalized = normalize_bbox(bbox)
        if normalized is not None:
            body["bbox"] = normalized
        data = self._client._request("POST", _ANALYST, json=body, retry=False)
        return AnalystBrief.model_validate(data)


class AsyncIntelligenceResource:
    def __init__(self, client: "AsyncClient") -> None:
        self._client = client

    async def assess(self, event_id: int, *, kind: str = "quick") -> Assessment:
        body: dict[str, Any] = {"eventId": event_id, "kind": kind}
        data = await self._client._request("POST", _ASSESS, json=body)
        return Assessment.model_validate(data)

    async def analyst(
        self, question: str, *, bbox: Optional[Sequence[float]] = None
    ) -> AnalystBrief:
        body: dict[str, Any] = {"question": question}
        normalized = normalize_bbox(bbox)
        if normalized is not None:
            body["bbox"] = normalized
        data = await self._client._request("POST", _ANALYST, json=body, retry=False)
        return AnalystBrief.model_validate(data)
