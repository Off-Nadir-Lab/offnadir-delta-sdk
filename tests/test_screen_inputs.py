"""The API accepts only the choices the app's screens offer; the SDK sends exactly those.

A retired parameter is refused by the server (400), so the SDK must not offer it either:
a keyword that exists here but fails there is worse than one that does not exist.
"""

import inspect
import json

import httpx
import pytest
import respx
from conftest import BASE_URL

WATCH = "3f1b2a00-0000-4000-8000-000000000000"


@respx.mock
def test_developments_take_the_date_range(client):
    route = respx.get(f"{BASE_URL}/api/v1/developments").mock(
        return_value=httpx.Response(200, json={"developments": [], "meta": {}})
    )
    client.developments.list(bbox=[22, 44, 40, 53], start_date="2026-09-21", end_date="2026-09-27")
    params = dict(httpx.QueryParams(route.calls.last.request.url.query))
    assert params == {
        "bbox": "22,44,40,53",
        "start_date": "2026-09-21",
        "end_date": "2026-09-27",
    }


@respx.mock
def test_developments_take_a_time_to_read_from(client):
    route = respx.get(f"{BASE_URL}/api/v1/developments").mock(
        return_value=httpx.Response(200, json={"developments": [], "meta": {}})
    )
    client.developments.list(bbox=[22, 44, 40, 53], since="2026-11-09T09:00:00Z")
    params = dict(httpx.QueryParams(route.calls.last.request.url.query))
    assert params == {"bbox": "22,44,40,53", "since": "2026-11-09T09:00:00Z"}


@respx.mock
def test_developments_take_a_time_to_read_up_to(client):
    route = respx.get(f"{BASE_URL}/api/v1/developments").mock(
        return_value=httpx.Response(200, json={"developments": [], "meta": {}})
    )
    client.developments.list(bbox=[136.5, 34.7, 137.2, 35.3], start_date="2026-11-07", until="2026-11-07T23:30:00Z")
    params = dict(httpx.QueryParams(route.calls.last.request.url.query))
    assert params == {"bbox": "136.5,34.7,137.2,35.3", "start_date": "2026-11-07", "until": "2026-11-07T23:30:00Z"}


@respx.mock
def test_imagery_takes_the_date_range(client):
    route = respx.get(f"{BASE_URL}/api/v1/imagery").mock(
        return_value=httpx.Response(200, json={"meta": {"count": 0}, "scenes": []})
    )
    client.imagery.search(bbox=[0, 0, 1, 1], start_date="2026-09-14", end_date="2026-09-27")
    params = dict(httpx.QueryParams(route.calls.last.request.url.query))
    assert params["start_date"] == "2026-09-14"
    assert params["end_date"] == "2026-09-27"
    assert "date" not in params and "days" not in params


@respx.mock
def test_imagery_takes_the_event_arguments_the_mcp_handoff_names(client):
    # OFF-83: search_imagery の full_records は event_date などを SDK 例に書くが、
    # SDK が受けず TypeError だった。
    route = respx.get(f"{BASE_URL}/api/v1/imagery").mock(
        return_value=httpx.Response(200, json={"meta": {"count": 0}, "scenes": []})
    )
    client.imagery.search(
        bbox=[100.4, 13.6, 100.8, 13.9],
        event_date="2026-09-26",
        event_point=[100.7485803, 13.6818767],
        event_aoi=[100.4, 13.6, 100.8, 13.9],
        event_timestamp="2026-09-26T06:00:00Z",
        cloud_cover_max=0,
    )
    params = dict(httpx.QueryParams(route.calls.last.request.url.query))
    assert params["event_date"] == "2026-09-26"
    assert params["event_point"] == "100.7485803,13.6818767"
    assert params["event_aoi"] == "100.4,13.6,100.8,13.9"
    assert params["event_timestamp"] == "2026-09-26T06:00:00Z"
    assert params["cloud_cover_max"] == "0"


@pytest.mark.parametrize(
    ("resource", "method", "retired"),
    [
        ("developments", "list", ("date", "days")),
        ("imagery", "search", ("date", "days")),
        (
            "standing_orders",
            "create",
            ("question", "cadence", "categories", "min_geoint_score", "min_new_events"),
        ),
        ("watches", "update", ("name",)),
    ],
)
def test_retired_inputs_are_not_offered(client, aclient, resource, method, retired):
    for c in (client, aclient):
        params = inspect.signature(getattr(getattr(c, resource), method)).parameters
        for name in retired:
            assert name not in params, f"{resource}.{method} still takes {name}"


@respx.mock
def test_standing_order_sends_only_what_watch_this_area_takes(client):
    route = respx.post(f"{BASE_URL}/api/v1/standing-orders").mock(
        return_value=httpx.Response(201, json={"order": {"id": "o1"}})
    )
    client.standing_orders.create(bbox=[55, 25, 57, 27], name="hormuz", notify_email=False)
    assert json.loads(route.calls.last.request.read()) == {
        "bbox": [55, 25, 57, 27],
        "name": "hormuz",
        "notify_email": False,
    }


@respx.mock
def test_standing_order_types_every_field_the_api_returns(client):
    # The shape of src/lib/standing/orders.ts StandingOrderView and StandingCreateResult (OFF-680).
    view = {
        "id": "o1",
        "name": "hormuz",
        "question": None,
        "cadence": "weekly",
        "active": True,
        "bbox": [55, 25, 57, 27],
        "categories": None,
        "min_geoint_level": 3,
        "notify_email": False,
        "last_checked_at": None,
        "last_run_at": None,
        "next_due_at": "2026-11-21T00:00:00Z",
        "quiet_checks": 0,
        "total_runs": 0,
        "source": {"event_id": "5e9a", "title": "Strait closure"},
    }
    respx.post(f"{BASE_URL}/api/v1/standing-orders").mock(
        return_value=httpx.Response(201, json={"order": view, "watch_id": "w1"})
    )
    res = client.standing_orders.create(bbox=[55, 25, 57, 27])
    order = res.order
    assert order is not None
    assert set(view) <= set(type(order).model_fields), "a returned field is not declared"
    assert order.model_extra == {}
    assert order.min_geoint_level == 3
    assert order.source is not None and order.source.title == "Strait closure"
    assert res.watch_id == "w1"


@respx.mock
def test_watch_update_sends_no_name(client):
    route = respx.patch(f"{BASE_URL}/api/v1/watches/{WATCH}").mock(
        return_value=httpx.Response(200, json={"watch": {"id": WATCH, "status": "paused"}})
    )
    client.watches.update(WATCH, status="paused", notify_email=True)
    assert json.loads(route.calls.last.request.read()) == {
        "status": "paused",
        "notify_email": True,
    }


@respx.mock
def test_monitoring_create_sends_the_satellite_the_form_offers(client):
    route = respx.post(f"{BASE_URL}/api/v1/monitoring").mock(
        return_value=httpx.Response(201, json={"area": {"id": "a1"}})
    )
    client.monitoring.create(
        bbox=[0, 0, 1, 1], metric="ships", satellite="NISAR_L2_GCOV_PROVISIONAL_V1"
    )
    body = json.loads(route.calls.last.request.content)
    assert body["satellite"] == "NISAR_L2_GCOV_PROVISIONAL_V1"


@respx.mock
def test_monitoring_create_omits_satellite_by_default(client):
    route = respx.post(f"{BASE_URL}/api/v1/monitoring").mock(
        return_value=httpx.Response(201, json={"area": {"id": "a1"}})
    )
    client.monitoring.create(bbox=[0, 0, 1, 1], metric="ndvi")
    assert "satellite" not in json.loads(route.calls.last.request.content)


@respx.mock
def test_signals_take_the_2026_10_17_filters(client):
    route = respx.get(f"{BASE_URL}/api/v1/signals").mock(
        return_value=httpx.Response(
            200, json={"meta": {"count": 0, "total_count": 0}, "signals": []}
        )
    )
    client.signals.list(
        min_impact=3,
        min_independent_sources=2,
        reach=["international"],
        threat_vector=["maritime", "aerial"],
        confirmation=["claimed", "disputed"],
        observable_from_orbit=True,
        sequences_only=True,
    )
    params = dict(httpx.QueryParams(route.calls.last.request.url.query))
    assert params["min_impact"] == "3"
    assert params["min_independent_sources"] == "2"
    assert params["reach"] == "international"
    assert params["threat_vector"] == "maritime,aerial"
    assert params["confirmation"] == "claimed,disputed"
    assert params["observable_from_orbit"] == "true"
    assert params["sequences_only"] == "true"


@respx.mock
def test_signals_take_countries(client):
    route = respx.get(f"{BASE_URL}/api/v1/signals").mock(
        return_value=httpx.Response(
            200, json={"meta": {"count": 0, "total_count": 0}, "signals": []}
        )
    )
    client.signals.list(countries=["UA", "Yemen"])
    params = dict(httpx.QueryParams(route.calls.last.request.url.query))
    assert params["countries"] == "UA,Yemen"


@respx.mock
def test_signals_leave_the_booleans_out_when_false(client):
    route = respx.get(f"{BASE_URL}/api/v1/signals").mock(
        return_value=httpx.Response(
            200, json={"meta": {"count": 0, "total_count": 0}, "signals": []}
        )
    )
    client.signals.list(observable_from_orbit=False, sequences_only=False)
    params = dict(httpx.QueryParams(route.calls.last.request.url.query))
    assert "observable_from_orbit" not in params
    assert "sequences_only" not in params
