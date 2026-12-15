import json

import httpx
import respx
from conftest import BASE_URL

EVENT = "8f2a1c44-9b3e-4d1a-8f6c-2f0b7d9e5a31"

PAYLOAD = {
    "meta": {"buffer_km": 25, "lookback_hours": 72, "events": 1},
    "voyages": [
        {
            "id": "MV-1",
            "route_km": 254.1,
            "transit": {"start": "2026-11-28T00:00:00.000Z", "end": "2026-11-29T12:00:00.000Z"},
            "checked": {
                "from": "2026-11-24T00:00:00.000Z",
                "through": "2026-11-27T00:00:00.000Z",
                "readable": True,
                "window_clamp": None,
            },
            "matches": [
                {
                    "event_id": EVENT,
                    "distance_km": 5.4,
                    "along_route_km": 141.2,
                    "timing": "before_transit",
                    "precision_km": None,
                    "point_basis": "named_waterway",
                    "location_level": "province",
                }
            ],
            "area_matches": [],
            "country_level": {"count": 2, "event_ids": ["a", "b"], "note": "..."},
            "truncated": False,
        }
    ],
    "events": [{"id": EVENT, "category": "armed_conflict"}],
}


@respx.mock
def test_route_check_posts_the_voyages_and_parses_the_result(client):
    route = respx.post(f"{BASE_URL}/api/v1/signals/route-check").mock(
        return_value=httpx.Response(200, json=PAYLOAD)
    )
    voyages = [
        {
            "id": "MV-1",
            "route": [[55.0, 26.0], [56.3, 26.55]],
            "window": {"start": "2026-11-28T00:00:00Z", "end": "2026-11-29T12:00:00Z"},
        }
    ]
    res = client.signals.route_check(voyages, buffer_km=25, categories=["armed_conflict"])

    sent = route.calls.last.request
    body = json.loads(sent.content)
    assert body == {"voyages": voyages, "buffer_km": 25, "categories": ["armed_conflict"]}
    v = res.voyages[0]
    assert (
        v.checked is not None
        and v.checked.from_ == "2026-11-24T00:00:00.000Z"
        and v.checked.readable is True
    )
    assert v.matches[0].distance_km == 5.4 and v.matches[0].timing == "before_transit"
    assert v.country_level is not None and v.country_level.count == 2
    assert res.event(EVENT) is not None and res.event(EVENT).category == "armed_conflict"
    assert res.event("missing") is None


@respx.mock
async def test_async_route_check(aclient):
    respx.post(f"{BASE_URL}/api/v1/signals/route-check").mock(
        return_value=httpx.Response(200, json=PAYLOAD)
    )
    res = await aclient.signals.route_check(
        [
            {
                "route": [[55.0, 26.0], [56.3, 26.55]],
                "window": {"start": "2026-11-28T00:00:00Z", "end": "2026-11-29T00:00:00Z"},
            }
        ]
    )
    assert res.voyages[0].id == "MV-1"
