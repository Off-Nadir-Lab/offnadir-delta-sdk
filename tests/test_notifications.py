"""Notifications over the SDK: the Notification Center, read and cleared from outside the app.

What these assertions protect:

* the **paths**: ``GET /api/v1/notifications`` and ``POST /api/v1/notifications/read``;
* filters are sent only when given, and ``unread_only`` goes as ``true``/``false``;
* ``iterate`` follows ``next_cursor`` until it is null;
* a withheld value reads as ``locked`` with the plan that opens it, never as a filled-in value;
* ``mark_read`` sends only what was passed — ``ids`` or ``all`` (optionally with ``watch_id``).
"""

import json

import httpx
import respx
from conftest import BASE_URL

WATCH = "3f1b2a00-0000-4000-8000-000000000000"


def _row(i, **extra):
    row = {
        "id": i,
        "kind": "monitoring_anomaly",
        "kind_label": "Anomaly",
        "line": "Anomaly in Ship count: 31 on 2026-09-28",
        "at": "2026-09-28",
        "created_at": "2026-09-28T06:00:00Z",
        "read_at": None,
        "emailed_at": None,
        "watch": {
            "id": WATCH,
            "name": "Strait of Hormuz",
            "target_type": "area",
            "path": f"/watchlist/{WATCH}",
        },
        "change": None,
        "hosts": [],
        "locked": False,
        "lock_plan": None,
        "event": None,
        "related_event": None,
    }
    row.update(extra)
    return row


@respx.mock
def test_list_sends_only_the_filters_given(client):
    route = respx.get(f"{BASE_URL}/api/v1/notifications").mock(
        return_value=httpx.Response(
            200, json={"notifications": [_row(1)], "unread_count": 3, "next_cursor": None}
        )
    )
    page = client.notifications.list(unread_only=True, watch_id=WATCH)
    params = dict(route.calls[0].request.url.params)
    assert params == {"unread_only": "true", "watch_id": WATCH}
    assert page.unread_count == 3
    assert len(page) == 1
    assert page.notifications[0].watch["name"] == "Strait of Hormuz"


@respx.mock
def test_a_withheld_value_reads_as_locked(client):
    respx.get(f"{BASE_URL}/api/v1/notifications").mock(
        return_value=httpx.Response(
            200,
            json={
                "notifications": [
                    _row(
                        2,
                        kind="event_development",
                        line="Facts changed — the value opens on Starter",
                        locked=True,
                        lock_plan="Starter",
                    )
                ],
                "unread_count": 1,
                "next_cursor": None,
            },
        )
    )
    n = client.notifications.list().notifications[0]
    assert n.locked is True
    assert n.lock_plan == "Starter"
    assert n.change is None


@respx.mock
def test_iterate_follows_the_cursor(client):
    route = respx.get(f"{BASE_URL}/api/v1/notifications").mock(
        side_effect=[
            httpx.Response(
                200,
                json={"notifications": [_row(3), _row(2)], "unread_count": 3, "next_cursor": "c1"},
            ),
            httpx.Response(
                200, json={"notifications": [_row(1)], "unread_count": 3, "next_cursor": None}
            ),
        ]
    )
    ids = [n.id for n in client.notifications.iterate(limit=2)]
    assert ids == [3, 2, 1]
    assert route.call_count == 2
    assert dict(route.calls[1].request.url.params) == {"limit": "2", "cursor": "c1"}


@respx.mock
def test_mark_read_sends_only_what_was_passed(client):
    route = respx.post(f"{BASE_URL}/api/v1/notifications/read").mock(
        return_value=httpx.Response(200, json={"updated": 2, "unread_count": 1})
    )
    res = client.notifications.mark_read(ids=[4, 5])
    assert json.loads(route.calls[0].request.read()) == {"ids": [4, 5]}
    assert res.updated == 2
    assert res.unread_count == 1

    client.notifications.mark_read(all=True, watch_id=WATCH)
    assert json.loads(route.calls[1].request.read()) == {"all": True, "watch_id": WATCH}


@respx.mock
async def test_async_list_and_mark_read(aclient):
    respx.get(f"{BASE_URL}/api/v1/notifications").mock(
        return_value=httpx.Response(
            200, json={"notifications": [_row(1)], "unread_count": 1, "next_cursor": None}
        )
    )
    respx.post(f"{BASE_URL}/api/v1/notifications/read").mock(
        return_value=httpx.Response(200, json={"updated": 1, "unread_count": 0})
    )
    ids = [n.id async for n in aclient.notifications.iterate()]
    assert ids == [1]
    res = await aclient.notifications.mark_read(all=True)
    assert res.unread_count == 0
