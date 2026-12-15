"""Transit anomalies (``transit_anomalies.list``, added 2026-10-07).

What these assertions protect:

* the call reaches ``GET /api/v1/transit-anomalies`` with no query parameter (the endpoint
  rejects any);
* the level survives the model as an index, ``anomaly`` being ``None`` for a place within its
  usual range, and ``level`` being ``None`` for a place not measured yet;
* a withheld level keeps its status while its numbers are ``None``;
* the async client has the same method.
"""

import httpx
import respx
from conftest import BASE_URL

_BODY = {
    "meta": {
        "as_of": "2026-09-28",
        "count": 3,
        "anomalous_count": 1,
        "definition": "Usual level: the median of the 7-day averages over the 12 weeks before.",
        "detail_included": True,
        "detail_required_plan": None,
        "notes": [],
        "attribution": "Sources: UN Global Platform; IMF PortWatch (portwatch.imf.org)",
    },
    "places": [
        {
            "entity_id": "5c1e0000",
            "name": "Example Strait",
            "lat": 26.6,
            "lng": 56.5,
            "status": "below",
            "level": {
                "as_of": "2026-09-28",
                "status": "below",
                "index": 57,
                "change": -0.427,
                "tanker_index": 56,
                "revised": False,
                "first_recorded_at": "2026-10-02T06:00:00+00:00",
            },
            "detail_withheld": False,
            "anomaly": {
                "direction": "below",
                "since": "2026-09-19",
                "days": 10,
                "event_id": "9a3d0000",
            },
        },
        {
            "entity_id": "0b7f0000",
            "name": "Example Canal",
            "lat": 30.6,
            "lng": 32.3,
            "status": "usual",
            "level": {
                "as_of": "2026-09-28",
                "status": "usual",
                "index": 98,
                "change": -0.021,
                "tanker_index": 103,
                "revised": False,
                "first_recorded_at": "2026-10-02T06:00:00+00:00",
            },
            "detail_withheld": False,
            "anomaly": None,
        },
        {
            "entity_id": "77aa0000",
            "name": "Example Passage",
            "lat": 1.0,
            "lng": 103.0,
            "status": "not_measured",
            "level": None,
            "detail_withheld": False,
            "anomaly": None,
        },
    ],
}


@respx.mock
def test_list_sends_no_parameters_and_keeps_the_index(client):
    route = respx.get(f"{BASE_URL}/api/v1/transit-anomalies").mock(
        return_value=httpx.Response(200, json=_BODY)
    )
    res = client.transit_anomalies.list()
    assert route.called
    assert dict(route.calls.last.request.url.params) == {}
    assert len(res) == 3
    first = res.places[0]
    assert first.status == "below"
    assert first.level["index"] == 57 and first.level["change"] == -0.427
    assert first.anomaly == {
        "direction": "below",
        "since": "2026-09-19",
        "days": 10,
        "event_id": "9a3d0000",
    }
    # None = within its usual range; a place not measured yet has no level at all.
    assert res.places[1].anomaly is None
    assert res.places[2].level is None
    assert [p.name for p in res.anomalous] == ["Example Strait"]


@respx.mock
def test_a_withheld_level_keeps_its_status(client):
    place = {
        **_BODY["places"][0],
        "detail_withheld": True,
        "level": {
            **_BODY["places"][0]["level"],
            "index": None,
            "change": None,
            "tanker_index": None,
            "revised": None,
        },
    }
    respx.get(f"{BASE_URL}/api/v1/transit-anomalies").mock(
        return_value=httpx.Response(
            200,
            json={"meta": {**_BODY["meta"], "detail_included": False}, "places": [place]},
        )
    )
    row = client.transit_anomalies.list().places[0]
    # None = not shown on this plan, not unknown; the status and the event are still there.
    assert row.detail_withheld is True and row.level["index"] is None
    assert row.status == "below" and row.anomaly["event_id"] == "9a3d0000"


@respx.mock
async def test_async_list(aclient):
    respx.get(f"{BASE_URL}/api/v1/transit-anomalies").mock(
        return_value=httpx.Response(200, json=_BODY)
    )
    res = await aclient.transit_anomalies.list()
    assert res.meta["anomalous_count"] == 1 and len(res.anomalous) == 1
