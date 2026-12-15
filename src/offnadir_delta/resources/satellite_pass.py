"""Pass resource: the 3-day pass — open, for 72 hours and without changing the plan, what the
cheapest paid plan lets you see (the full event detail, Real-time and Date range, the longer
history, the filters, the weekly report) plus VIIRS and NISAR viewing. Paid in tokens.

Work (more watches, standing orders, monitoring, ship detection, export) stays on the plan, as do
Pro's sections. The first pass of an account is free once (``first_pass_free`` on the state,
``free`` on the purchase). Buying while a pass is active extends it, so a retried purchase
lengthens the pass rather than losing tokens.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..models import SatellitePassPurchase, SatellitePassState

if TYPE_CHECKING:
    from ..client import AsyncClient, Client

_SATELLITE_PASS = "/api/v1/satellite-pass"


class SatellitePassResource:
    def __init__(self, client: "Client") -> None:
        self._client = client

    def get(self) -> SatellitePassState:
        """Return the pass in force, what one costs and opens on your plan (free)."""
        data = self._client._request("GET", _SATELLITE_PASS)
        return SatellitePassState.model_validate(data)

    def buy(self) -> SatellitePassPurchase:
        """Buy one 3-day pass (metered — see ``get().offer``; the first one is free)."""
        data = self._client._request("POST", _SATELLITE_PASS, retry=False)
        return SatellitePassPurchase.model_validate(data)


class AsyncSatellitePassResource:
    def __init__(self, client: "AsyncClient") -> None:
        self._client = client

    async def get(self) -> SatellitePassState:
        data = await self._client._request("GET", _SATELLITE_PASS)
        return SatellitePassState.model_validate(data)

    async def buy(self) -> SatellitePassPurchase:
        data = await self._client._request("POST", _SATELLITE_PASS, retry=False)
        return SatellitePassPurchase.model_validate(data)
