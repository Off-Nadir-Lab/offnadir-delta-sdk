"""Transit anomalies resource: ship transits at straits and canals against their usual level.

A transit anomaly is a **measurement, not a report**. For every strait and canal where ship
transits are measured (Hormuz, Suez, Bab el-Mandeb, Malacca, Bosporus, Panama, the Taiwan
Strait and others) this returns whether the 7-day average of transits is within its usual
range (``status``: ``"usual"`` / ``"below"`` / ``"above"`` / ``"not_measured"``) and the
latest ``level`` as an index computed by this product: the 7-day average with the usual
level set to 100 (``index``), the change against usual (``change``, ``0.05`` = +5%), the
same index for tankers alone (``tanker_index``) and ``revised`` when the underlying figure
changed after it was first recorded. ``year_ago_index`` is the same 7-day average against the
usual level of the same weeks a year earlier (52 weeks before), ``usual_vs_year_ago`` the usual
level itself on that scale and ``tanker_year_ago_index`` the same for tankers — they do not
change ``status``; a place that stayed far below its level of a year before for 12 weeks or
more reads ``index`` ≈100 and ``"usual"``. **Ship counts are not returned.**
``meta["definition"]`` says what "usual" means.

While a place is outside its usual range, ``anomaly`` gives the ``direction``, ``since`` (the
first day of the current unbroken run), ``days`` and ``event_id`` — the event recorded for it,
the same id ``signals.list(categories=["transit_anomaly"])`` returns, so the event methods work
on it (``None`` when no event is linked). ``entity_id`` is the registry id ``entities.get``
takes.

It never states a cause: weather, holidays, a closure, an attack and re-routing all change
the number of ships. The measure comes from ship tracking (AIS) signals and covers
container, dry bulk, general cargo, ro-ro and tanker ships.

The underlying measurements are updated weekly, so a change becomes visible 4 to 11 days
after it happens; ``meta["as_of"]`` is the latest day measured, not today.

The numbers need a plan with the full event detail. Without it every place still returns
its ``status``, ``anomaly`` and ``event_id``, with ``detail_withheld=True`` and ``None`` in
the numeric fields of ``level`` (not shown, not unknown).

Costs the same as a page of signals. Takes no arguments — every place comes in one response.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..models import TransitAnomaliesResponse

if TYPE_CHECKING:
    from ..client import AsyncClient, Client

_PATH = "/api/v1/transit-anomalies"


class TransitAnomaliesResource:
    def __init__(self, client: "Client") -> None:
        self._client = client

    def list(self) -> TransitAnomaliesResponse:
        """Every place where ship transits are measured, with its latest level.

        Places outside their usual range come first, then by name. ``meta["anomalous_count"]``
        says how many are outside it.
        """
        data = self._client._request("GET", _PATH)
        return TransitAnomaliesResponse.model_validate(data)


class AsyncTransitAnomaliesResource:
    def __init__(self, client: "AsyncClient") -> None:
        self._client = client

    async def list(self) -> TransitAnomaliesResponse:
        data = await self._client._request("GET", _PATH)
        return TransitAnomaliesResponse.model_validate(data)
