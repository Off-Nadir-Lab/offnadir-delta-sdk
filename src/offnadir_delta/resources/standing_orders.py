"""Standing orders resource: put an area under continuous watch.

Creating, listing and running an order are FREE. An order checks its area weekly and,
when new events cross the reporting bar, sends a deterministic digest of them — no model
is run and nothing is charged.

An order joins the Watchlist when it is created: pause, resume or remove it through that
watch (``client.watches.pause`` / ``resume`` / ``delete``), as in the app.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional, Sequence

from ..models import StandingOrderResponse, StandingOrdersResponse

if TYPE_CHECKING:
    from ..client import AsyncClient, Client

_ORDERS = "/api/v1/standing-orders"


def _create_body(
    bbox: Sequence[float],
    name: Optional[str],
    notify_email: Optional[bool],
) -> dict[str, Any]:
    body: dict[str, Any] = {"bbox": list(bbox)}
    for key, value in (
        ("name", name),
        ("notify_email", notify_email),
    ):
        if value is not None:
            body[key] = value
    return body


class StandingOrdersResource:
    def __init__(self, client: "Client") -> None:
        self._client = client

    def list(self) -> StandingOrdersResponse:
        """What is being watched, and what the plan still allows (free)."""
        return StandingOrdersResponse.model_validate(self._client._request("GET", _ORDERS))

    def create(
        self,
        *,
        bbox: Sequence[float],
        name: Optional[str] = None,
        notify_email: Optional[bool] = None,
    ) -> StandingOrderResponse:
        """Watch an area — the app's "Watch this area" (free: checks run no
        model and are not charged).

        The order checks the area weekly for new events and notifies only when something
        crossed the reporting bar. It takes what the app offers: the area, a ``name`` and
        ``notify_email`` (default True). A question, cadence, categories or thresholds are
        not accepted.
        """
        body = _create_body(bbox, name, notify_email)
        data = self._client._request("POST", _ORDERS, json=body)
        return StandingOrderResponse.model_validate(data)


class AsyncStandingOrdersResource:
    def __init__(self, client: "AsyncClient") -> None:
        self._client = client

    async def list(self) -> StandingOrdersResponse:
        return StandingOrdersResponse.model_validate(await self._client._request("GET", _ORDERS))

    async def create(
        self,
        *,
        bbox: Sequence[float],
        name: Optional[str] = None,
        notify_email: Optional[bool] = None,
    ) -> StandingOrderResponse:
        """See :meth:`StandingOrdersResource.create`."""
        body = _create_body(bbox, name, notify_email)
        data = await self._client._request("POST", _ORDERS, json=body)
        return StandingOrderResponse.model_validate(data)
