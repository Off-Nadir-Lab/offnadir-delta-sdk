"""Intelligence resource: AI assessment and the analyst agent.

These endpoints are paid for with tokens. The analyst also follows the key
owner's plan (whether Delta Agent is included, and how many questions a month);
a refusal is a :class:`~offnadir_delta.errors.PermissionDeniedError` (403) whose
``denial`` names the plan that opens it. A request with an insufficient
balance gets a :class:`~offnadir_delta.errors.InsufficientTokensError` (402);
call :meth:`~offnadir_delta.resources.usage.UsageResource.get` (free) first to
check the balance before a metered call.

The analyst endpoint is **hybrid-async**: a run that finishes within the
server's ~95s window returns the brief directly (as before); a longer run
returns 202 with a job id and completes in the background. Poll it with
:meth:`~IntelligenceResource.get_job` (free) or let
:meth:`~IntelligenceResource.analyst_and_wait` do the polling for you. The run
is charged exactly once, when it completes — never for a lost result.
"""

from __future__ import annotations

import asyncio
import time
from typing import TYPE_CHECKING, Any, Optional, Sequence, Union

from .._transport import normalize_bbox
from ..errors import APITimeoutError, OffnadirError
from ..models import AnalystBrief, AnalystJob, AnalystJobPending, Assessment

if TYPE_CHECKING:
    from ..client import AsyncClient, Client

_ASSESS = "/api/v1/assess"
_ANALYST = "/api/v1/analyst"


def _idempotency_headers(idempotency_key: Optional[str]) -> Optional[dict[str, str]]:
    return {"Idempotency-Key": idempotency_key} if idempotency_key else None


def _parse_analyst(data: dict[str, Any]) -> Union[AnalystBrief, AnalystJobPending]:
    """Split the analyst's hybrid response: 202 pending body vs. 200 brief body."""
    if data.get("status") == "processing" and "job_id" in data:
        return AnalystJobPending.model_validate(data)
    return AnalystBrief.model_validate(data)


def _finished_brief(job: AnalystJob) -> Optional[AnalystBrief]:
    """Map a polled job to its brief once done; raise if the run failed."""
    if job.status == "done":
        return AnalystBrief(brief=job.brief, meta=job.meta)
    if job.status == "error":
        raise OffnadirError(
            f"Analyst job {job.job_id} failed: {job.error or 'unknown error'}"
            " (nothing was charged; retry with a new idempotency_key)"
        )
    return None


def _wait_timeout(job_id: str, timeout: float) -> APITimeoutError:
    return APITimeoutError(
        f"Analyst job {job_id} did not finish within {timeout:g}s; the run continues"
        " server-side — fetch it later with get_job() at no extra charge"
    )


class IntelligenceResource:
    def __init__(self, client: "Client") -> None:
        self._client = client

    def assess(self, event_id: str, *, kind: str = "quick") -> Assessment:
        """Assess a signal with AI (metered: 5 quick / 15 deep tokens).

        Results are cached per (account, event, kind): re-assessing the same
        event returns the cached analysis with no additional charge. A signal
        with no satellite-imageable footprint is rejected *before* any token
        is charged with a :class:`~offnadir_delta.errors.NotObservableError`
        (422) — pre-filter with ``signals.list(observability="observable")``.
        """
        body: dict[str, Any] = {"eventId": event_id, "kind": kind}
        data = self._client._request("POST", _ASSESS, json=body)
        return Assessment.model_validate(data)

    def analyst(
        self,
        question: str,
        *,
        bbox: Optional[Sequence[float]] = None,
        idempotency_key: Optional[str] = None,
    ) -> Union[AnalystBrief, AnalystJobPending]:
        """Ask the analyst agent a free-form question (metered 5-123 tokens).

        Returns the :class:`~offnadir_delta.models.AnalystBrief` when the run
        finishes within the server's ~95s window; a longer run returns an
        :class:`~offnadir_delta.models.AnalystJobPending` (HTTP 202) whose
        ``job_id`` you poll with :meth:`get_job` (free) — or use
        :meth:`analyst_and_wait` to do both in one call. The run is charged
        only when it completes.

        Timing: most questions finish in ~30-90s; a complex brief (satellite-imagery
        lookups or many sources) can take 2-3 minutes, so expect the 202/poll path
        for those.

        Pass ``idempotency_key`` (any unique string you choose) to make
        re-sends safe: the same key resolves to the same run, so a re-send
        after a timeout re-fetches the finished brief without a second charge.
        Without a key the call is **not idempotent** and is never retried
        automatically — a repeated call is charged again. Keep questions to
        <= 500 characters.
        """
        body: dict[str, Any] = {"question": question}
        normalized = normalize_bbox(bbox)
        if normalized is not None:
            body["bbox"] = normalized
        data = self._client._request(
            "POST",
            _ANALYST,
            json=body,
            headers=_idempotency_headers(idempotency_key),
            retry=False,
        )
        return _parse_analyst(data)

    def get_job(self, job_id: str) -> AnalystJob:
        """Fetch the state of an async analyst run by job id (free).

        ``status`` is ``running``, ``done`` (``brief`` and ``meta.tokens``
        populated), or ``error``. A job is visible only to the API key that
        created it; an unknown id raises
        :class:`~offnadir_delta.errors.NotFoundError`.
        """
        data = self._client._request("GET", f"{_ANALYST}/{job_id}")
        return AnalystJob.model_validate(data)

    def analyst_and_wait(
        self,
        question: str,
        *,
        bbox: Optional[Sequence[float]] = None,
        idempotency_key: Optional[str] = None,
        poll_interval: float = 5.0,
        timeout: float = 300.0,
    ) -> AnalystBrief:
        """Ask the analyst and block until the brief is ready (metered 5-123 tokens).

        Convenience wrapper over :meth:`analyst`: when the server answers 202,
        polls :meth:`get_job` (free) every ``poll_interval`` seconds until the
        run is ``done``. Raises :class:`~offnadir_delta.errors.APITimeoutError`
        after ``timeout`` seconds — the run keeps going server-side, so fetch
        it later with :meth:`get_job` (or re-send the same ``idempotency_key``)
        at no extra charge — and :class:`~offnadir_delta.errors.OffnadirError`
        if the run itself failed (nothing charged).
        """
        result = self.analyst(question, bbox=bbox, idempotency_key=idempotency_key)
        if isinstance(result, AnalystBrief):
            return result
        deadline = time.monotonic() + timeout
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise _wait_timeout(result.job_id, timeout)
            time.sleep(min(poll_interval, remaining))
            brief = _finished_brief(self.get_job(result.job_id))
            if brief is not None:
                return brief


class AsyncIntelligenceResource:
    def __init__(self, client: "AsyncClient") -> None:
        self._client = client

    async def assess(self, event_id: str, *, kind: str = "quick") -> Assessment:
        body: dict[str, Any] = {"eventId": event_id, "kind": kind}
        data = await self._client._request("POST", _ASSESS, json=body)
        return Assessment.model_validate(data)

    async def analyst(
        self,
        question: str,
        *,
        bbox: Optional[Sequence[float]] = None,
        idempotency_key: Optional[str] = None,
    ) -> Union[AnalystBrief, AnalystJobPending]:
        body: dict[str, Any] = {"question": question}
        normalized = normalize_bbox(bbox)
        if normalized is not None:
            body["bbox"] = normalized
        data = await self._client._request(
            "POST",
            _ANALYST,
            json=body,
            headers=_idempotency_headers(idempotency_key),
            retry=False,
        )
        return _parse_analyst(data)

    async def get_job(self, job_id: str) -> AnalystJob:
        data = await self._client._request("GET", f"{_ANALYST}/{job_id}")
        return AnalystJob.model_validate(data)

    async def analyst_and_wait(
        self,
        question: str,
        *,
        bbox: Optional[Sequence[float]] = None,
        idempotency_key: Optional[str] = None,
        poll_interval: float = 5.0,
        timeout: float = 300.0,
    ) -> AnalystBrief:
        result = await self.analyst(question, bbox=bbox, idempotency_key=idempotency_key)
        if isinstance(result, AnalystBrief):
            return result
        deadline = time.monotonic() + timeout
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise _wait_timeout(result.job_id, timeout)
            await asyncio.sleep(min(poll_interval, remaining))
            brief = _finished_brief(await self.get_job(result.job_id))
            if brief is not None:
                return brief
