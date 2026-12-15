"""Aircraft types and ground units through the vessel resource (added 2026-11-27, OFF-944).

What these assertions protect:

* ``asset_log`` reaches ``GET /api/v1/vessels`` with ``asset_key`` only, and ``kind`` /
  ``asset`` survive the model;
* ``for_event`` and ``roster`` send ``kind`` and ``country`` only when given, so the ship calls
  (no ``kind``) are exactly what they were before.
"""

import httpx
import respx
from conftest import BASE_URL

_LOG = {
    "kind": "aircraft",
    "basis": "found",
    "asset": {
        "asset_key": "air:RU:TU-95",
        "kind": "aircraft",
        "country": "RU",
        "label": "Tu-95MS",
        "activity": [
            {"event_id": "e1", "sources": [{"field": "headline", "url": "https://example.test/a"}]}
        ],
        "other_mentions": {},
        "notes": {"count": "Each row is one event ..."},
    },
    "plan_lock": None,
    "rules": {"window_days": 90},
}


@respx.mock
def test_asset_log_sends_the_key_and_keeps_kind_and_asset(client):
    route = respx.get(f"{BASE_URL}/api/v1/vessels").mock(
        return_value=httpx.Response(200, json=_LOG)
    )
    res = client.vessels.asset_log("air:RU:TU-95")
    assert dict(route.calls.last.request.url.params) == {"asset_key": "air:RU:TU-95"}
    assert res.kind == "aircraft"
    assert res.asset is not None
    assert res.asset["activity"][0]["sources"][0]["url"] == "https://example.test/a"


@respx.mock
def test_for_event_and_roster_send_kind_and_country_only_when_given(client):
    route = respx.get(f"{BASE_URL}/api/v1/vessels").mock(
        return_value=httpx.Response(200, json={"basis": "found", "plan_lock": None, "rules": {}})
    )
    client.vessels.for_event("e1")
    assert dict(route.calls.last.request.url.params) == {"event_id": "e1"}
    client.vessels.for_event("e1", kind="ground_unit")
    assert dict(route.calls.last.request.url.params) == {"event_id": "e1", "kind": "ground_unit"}
    client.vessels.roster()
    assert dict(route.calls.last.request.url.params) == {}
    client.vessels.roster(navy="CN")
    assert dict(route.calls.last.request.url.params) == {"navy": "CN"}
    client.vessels.roster(kind="aircraft", country="CN")
    assert dict(route.calls.last.request.url.params) == {"kind": "aircraft", "country": "CN"}
