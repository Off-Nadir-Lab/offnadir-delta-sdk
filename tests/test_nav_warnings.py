"""Navigational warnings (added 2026-12-06, OFF-1328).

What these assertions protect:

* ``list`` reaches ``GET /api/v1/nav-warnings`` with no parameters and ``from`` survives the model
  as ``from_``;
* ``for_event`` sends ``event_id`` only, and ``overlaps`` / ``not_checked`` survive the model.
"""

import httpx
import respx
from conftest import BASE_URL

_LIST = {
    "basis": "found",
    "from": "2026-12-06T12:40:00.000Z",
    "to": "2026-12-09T12:40:00.000Z",
    "warnings": [{"msg_id": "HYDROPAC 3490/26", "kind": "gunnery", "areas": []}],
    "feed": {"last_seen_at": "2026-12-06T12:31:54Z", "since": "2026-12-02T01:57:46Z", "stale": False},
    "note": "Navigational warnings announce areas and schedules, not ship positions.",
    "attribution": "Source: U.S. National Geospatial-Intelligence Agency",
    "plan_lock": None,
}

_EVENT = {
    "basis": "found",
    "event_id": "11111111-2222-4333-8444-555555555555",
    "from": None,
    "to": None,
    "not_checked": "no_point",
    "overlaps": [],
    "feed": _LIST["feed"],
    "note": _LIST["note"],
    "attribution": _LIST["attribution"],
    "plan_lock": None,
}


@respx.mock
def test_list_sends_no_params_and_keeps_from(client):
    route = respx.get(f"{BASE_URL}/api/v1/nav-warnings").mock(return_value=httpx.Response(200, json=_LIST))
    res = client.nav_warnings.list()
    assert dict(route.calls.last.request.url.params) == {}
    assert res.from_ == "2026-12-06T12:40:00.000Z"
    assert res.warnings[0]["msg_id"] == "HYDROPAC 3490/26"
    assert res.feed["stale"] is False


@respx.mock
def test_for_event_sends_the_event_id(client):
    route = respx.get(f"{BASE_URL}/api/v1/nav-warnings").mock(return_value=httpx.Response(200, json=_EVENT))
    res = client.nav_warnings.for_event(_EVENT["event_id"])
    assert dict(route.calls.last.request.url.params) == {"event_id": _EVENT["event_id"]}
    assert res.not_checked == "no_point"
    assert res.overlaps == []
