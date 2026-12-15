"""Notifications resource: what changed across your watches (the Notification Center).

Every change a watch reports — an event development, a newly related event, an anomaly in a
measurement, a new event at a site, a new scene, a fired standing order — is kept as one
notification with a read/unread state. It is the same ledger as the bell in the app and the Watch
update emails, so marking one read here clears it there too. Free: nothing here runs a model.

A value the key owner's plan does not open is withheld in the notification itself: ``locked`` is
True and ``lock_plan`` names the plan that opens it. It is never filled in.

``channel`` is where notifications are delivered besides the app and email (one per account):
a Slack or Discord channel, or a signed webhook of your own. Connecting Slack or Discord happens in
the app, through their own consent screen; a webhook is registered here with
``channel.connect_webhook(url)``. Here you can also read the channel, disconnect it, send a test
message and re-deliver missed notifications to a webhook. Which watches deliver there is
``notify_chat`` on each watch.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, AsyncIterator, Iterator, Optional, Sequence

from ..models import (
    Notification,
    NotificationChannelDisconnectResponse,
    NotificationChannelResponse,
    NotificationChannelTestResponse,
    NotificationReplayResponse,
    NotificationsPage,
    NotificationsReadResponse,
    NotificationWebhookResponse,
)

if TYPE_CHECKING:
    from ..client import AsyncClient, Client

_NOTIFICATIONS = "/api/v1/notifications"
_READ = "/api/v1/notifications/read"
_CHANNEL = "/api/v1/notification-channel"
_CHANNEL_TEST = "/api/v1/notification-channel/test"
_CHANNEL_WEBHOOK = "/api/v1/notification-channel/webhook"
_CHANNEL_REPLAY = "/api/v1/notification-channel/replay"


def _replay_body(since: str, until: Optional[str]) -> dict[str, Any]:
    body: dict[str, Any] = {"since": since}
    if until is not None:
        body["until"] = until
    return body


def _list_params(
    unread_only: Optional[bool],
    kind: Optional[str],
    watch_id: Optional[str],
    limit: Optional[int],
    cursor: Optional[str],
) -> dict[str, Any]:
    return {
        "unread_only": unread_only,
        "kind": kind,
        "watch_id": watch_id,
        "limit": limit,
        "cursor": cursor,
    }


def _read_body(
    ids: Optional[Sequence[int]], all: Optional[bool], watch_id: Optional[str]
) -> dict[str, Any]:
    body: dict[str, Any] = {}
    if ids is not None:
        body["ids"] = list(ids)
    if all is not None:
        body["all"] = all
    if watch_id is not None:
        body["watch_id"] = watch_id
    return body


class NotificationChannelResource:
    """Your channel for watch notifications: Slack, Discord or a signed webhook (free)."""

    def __init__(self, client: "Client") -> None:
        self._client = client

    def get(self) -> NotificationChannelResponse:
        """The connected channel (or None) and the providers that can be connected.

        The webhook URL is never returned.
        """
        data = self._client._request("GET", _CHANNEL)
        return NotificationChannelResponse.model_validate(data)

    def delete(self) -> NotificationChannelDisconnectResponse:
        """Disconnect the channel. Watches keep ``notify_chat``, so reconnecting resumes posting."""
        data = self._client._request("DELETE", _CHANNEL)
        return NotificationChannelDisconnectResponse.model_validate(data)

    def test(self) -> NotificationChannelTestResponse:
        """Post one confirmation message and report whether the provider accepted it."""
        data = self._client._request("POST", _CHANNEL_TEST)
        return NotificationChannelTestResponse.model_validate(data)

    def connect_webhook(self, url: str) -> NotificationWebhookResponse:
        """Register an https URL as the channel (replaces the current one).

        Every delivery is a JSON POST with ``X-Delta-Signature: t=<unix>,v1=<hex>``, where v1 is
        HMAC-SHA256(signing_secret, "<t>.<raw body>"). ``signing_secret`` is returned only in this
        response; register again for a new one. Not retried automatically.
        """
        data = self._client._request("POST", _CHANNEL_WEBHOOK, json={"url": url})
        return NotificationWebhookResponse.model_validate(data)

    def replay(self, *, since: str, until: Optional[str] = None) -> NotificationReplayResponse:
        """Re-deliver the notifications recorded between ``since`` and ``until`` to the webhook.

        Window at most 7 days, ``since`` at most 30 days ago, 200 changes per call. Each delivery
        carries ``"replay": true`` and every change its ledger ``id``. Webhook channels only.
        """
        data = self._client._request("POST", _CHANNEL_REPLAY, json=_replay_body(since, until))
        return NotificationReplayResponse.model_validate(data)


class AsyncNotificationChannelResource:
    """See :class:`NotificationChannelResource`."""

    def __init__(self, client: "AsyncClient") -> None:
        self._client = client

    async def get(self) -> NotificationChannelResponse:
        data = await self._client._request("GET", _CHANNEL)
        return NotificationChannelResponse.model_validate(data)

    async def delete(self) -> NotificationChannelDisconnectResponse:
        data = await self._client._request("DELETE", _CHANNEL)
        return NotificationChannelDisconnectResponse.model_validate(data)

    async def test(self) -> NotificationChannelTestResponse:
        data = await self._client._request("POST", _CHANNEL_TEST)
        return NotificationChannelTestResponse.model_validate(data)

    async def connect_webhook(self, url: str) -> NotificationWebhookResponse:
        data = await self._client._request("POST", _CHANNEL_WEBHOOK, json={"url": url})
        return NotificationWebhookResponse.model_validate(data)

    async def replay(
        self, *, since: str, until: Optional[str] = None
    ) -> NotificationReplayResponse:
        data = await self._client._request("POST", _CHANNEL_REPLAY, json=_replay_body(since, until))
        return NotificationReplayResponse.model_validate(data)


class NotificationsResource:
    def __init__(self, client: "Client") -> None:
        self._client = client
        self.channel = NotificationChannelResource(client)

    def list(
        self,
        *,
        unread_only: Optional[bool] = None,
        kind: Optional[str] = None,
        watch_id: Optional[str] = None,
        limit: Optional[int] = None,
        cursor: Optional[str] = None,
    ) -> NotificationsPage:
        """Notifications newest first (free).

        ``kind`` is one of ``event_development``, ``related_event``, ``monitoring_anomaly``,
        ``site_event``, ``new_imagery``, ``standing_order``, ``sequence_incident`` (a new
        separate incident was added to a watched event made of several incidents),
        ``vessel_observed`` (a new report of where a watched vessel was) or ``route_trigger``
        (a review condition of a watched route was met). ``watch_id``
        keeps one watch's notifications. ``limit`` is 1–100 (default 20). ``unread_count`` on
        the page is your total unread, regardless of the filters. Listing does not mark anything
        read.
        """
        data = self._client._request(
            "GET",
            _NOTIFICATIONS,
            params=_list_params(unread_only, kind, watch_id, limit, cursor),
        )
        return NotificationsPage.model_validate(data)

    def iterate(
        self,
        *,
        unread_only: Optional[bool] = None,
        kind: Optional[str] = None,
        watch_id: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> Iterator[Notification]:
        """Iterate over every notification across pages, following ``next_cursor`` (free)."""
        cursor: Optional[str] = None
        while True:
            page = self.list(
                unread_only=unread_only, kind=kind, watch_id=watch_id, limit=limit, cursor=cursor
            )
            yield from page.notifications
            if not page.next_cursor:
                return
            cursor = page.next_cursor

    def mark_read(
        self,
        *,
        ids: Optional[Sequence[int]] = None,
        all: Optional[bool] = None,
        watch_id: Optional[str] = None,
    ) -> NotificationsReadResponse:
        """Mark notifications read (free).

        Pass ``ids`` (1–500 notification ids) or ``all=True``; add ``watch_id`` to limit either
        to one watch. Notifications already read keep the time they were first read. Returns
        how many were marked and the unread total after.
        """
        data = self._client._request("POST", _READ, json=_read_body(ids, all, watch_id))
        return NotificationsReadResponse.model_validate(data)


class AsyncNotificationsResource:
    def __init__(self, client: "AsyncClient") -> None:
        self._client = client
        self.channel = AsyncNotificationChannelResource(client)

    async def list(
        self,
        *,
        unread_only: Optional[bool] = None,
        kind: Optional[str] = None,
        watch_id: Optional[str] = None,
        limit: Optional[int] = None,
        cursor: Optional[str] = None,
    ) -> NotificationsPage:
        data = await self._client._request(
            "GET",
            _NOTIFICATIONS,
            params=_list_params(unread_only, kind, watch_id, limit, cursor),
        )
        return NotificationsPage.model_validate(data)

    async def iterate(
        self,
        *,
        unread_only: Optional[bool] = None,
        kind: Optional[str] = None,
        watch_id: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> AsyncIterator[Notification]:
        cursor: Optional[str] = None
        while True:
            page = await self.list(
                unread_only=unread_only, kind=kind, watch_id=watch_id, limit=limit, cursor=cursor
            )
            for notification in page.notifications:
                yield notification
            if not page.next_cursor:
                return
            cursor = page.next_cursor

    async def mark_read(
        self,
        *,
        ids: Optional[Sequence[int]] = None,
        all: Optional[bool] = None,
        watch_id: Optional[str] = None,
    ) -> NotificationsReadResponse:
        data = await self._client._request("POST", _READ, json=_read_body(ids, all, watch_id))
        return NotificationsReadResponse.model_validate(data)
