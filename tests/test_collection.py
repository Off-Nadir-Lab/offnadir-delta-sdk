"""Collection / standing-orders / version resources (SDK 0.4.0).

These fixtures are the SHAPES THE LIVE API ACTUALLY RETURNS, captured 2026-07-28 against
production — not the shapes the MCP tools return. The first draft of these models was
written from the MCP tool descriptions and got three of them wrong (`targets` vs
`priority.top_priorities`, `events` vs `survey.events`, `max_elevation_deg` vs
`peak_elevation_deg`), which typed access would have swallowed as empty lists.
"""

import httpx
import respx
from conftest import BASE_URL

PLAN = {
    "meta": {"tokens": {"charged": 4, "remaining": 100}},
    "plan": {
        "event_id": "8f2a1c44-9b3e-4d1a-8f6c-2f0b7d9e5a31",
        "merged_from_request": False,
        "analysis_goal": "damage_assessment",
        "steps": [
            {
                "collection": "sentinel-1-grd",
                "query_reason": "all-weather look",
                "dedupe_key": "d622e8b49e22",
                "returned_count": 6,
                "usable_count": 6,
                "sar_pair_status": "not_ready",
            },
            {"collection": "sentinel-2-l2a", "returned_count": 7, "usable_count": 7},
        ],
        "summary": "SAR + optical planned once each.",
    },
}

PRIORITY = {
    "meta": {"tokens": {"charged": 1, "remaining": 99}},
    "priority": {
        "total_available": 34,
        "eligible_count": 2,
        "returned": 2,
        "excluded": {
            "nothing_to_image": 9,
            "geoint_below_floor": 0,
            "not_plottable": 3,
            "not_observable": 20,
        },
        "examined": 2,
        "page_capped": False,
        "top_priorities": [
            {
                "event_id": "8f2a1c44-9b3e-4d1a-8f6c-2f0b7d9e5a31",
                "title": "Strike on port terminal",
                "location": "Odesa, Ukraine",
                "spec_class": "hr",
                "rs_level": "GSD<10m",
                "importance": 0.82,
                "stage": "pinpointed",
                "first_reported_at": "2026-07-28T03:00:00Z",
                "occurred_at": None,
                "occurred_at_unknown": "not_stated",
                "distinct_hosts": 12,
            },
            {
                "event_id": "2c9d5e10-7b6a-4f3e-9a1d-5e8c0b2f4a67",
                "title": "Wildfire",
                "spec_class": "coarse",
                "rs_level": "GSD<100m",
                "importance": 0.41,
                "stage": "localized",
                "distinct_hosts": 3,
            },
        ],
    },
}

SURVEY = {
    "meta": {"tokens": {"charged": 1, "remaining": 98}},
    "survey": {
        "sensor": "sentinel-1",
        "total_in_window": 34,
        "observable_count": 4,
        "not_observable_count": 30,
        "collection_ready_count": 0,
        "events": [
            {
                "event_id": "8f2a1c44-9b3e-4d1a-8f6c-2f0b7d9e5a31",
                "headline": "Strike",
                "stage": "pinpointed",
                "collection_ready": False,
                "plottable": True,
            }
        ],
    },
}

PASSES = {
    "meta": {"tokens": {"charged": 2, "remaining": 96}},
    "retrieval_ok": True,
    "passes": [
        {
            "satellite": "ICEYE-X56",
            "family_key": "iceye",
            "sensor": "sar",
            "collection_mode": "agile",
            "start": "2026-07-28T09:34:51Z",
            "peak_elevation_deg": 80.7,
            "off_nadir_deg": 8.5,
            "sunlit": False,
            "access": "in_off_nadir_cone",
            "tle_age_days": 0.4,
        }
    ],
}

ORDER = {"id": "o1", "name": "hormuz", "active": True}
ORDERS = {"orders": [ORDER], "limits": {"used": 1, "remaining": 4}}
ORDER_CREATED = {"summary": "Watching hormuz weekly.", "order": ORDER, "watch_id": "w1"}
VERSION = {
    "name": "off-nadir-delta",
    "version": "1.7.1",
    "tool_count": 17,
    "schema_hash": "3def58de7ed8",
}


@respx.mock
def test_plan_parses_steps(client):
    respx.get(f"{BASE_URL}/api/v1/collection/plan").mock(
        return_value=httpx.Response(200, json=PLAN)
    )
    res = client.collection.plan(
        event_id="8f2a1c44-9b3e-4d1a-8f6c-2f0b7d9e5a31", analysis_goal="damage_assessment"
    )
    assert res.plan is not None
    assert res.plan.event_id == "8f2a1c44-9b3e-4d1a-8f6c-2f0b7d9e5a31"
    assert res.plan.merged_from_request is False
    assert [s.collection for s in res.plan.steps] == ["sentinel-1-grd", "sentinel-2-l2a"]
    assert res.plan.steps[0].sar_pair_status == "not_ready"
    assert res.tokens is not None and res.tokens.charged == 4


@respx.mock
def test_plan_sends_required_detail_only_when_given(client):
    # OFF-410: the purpose's level of detail reaches the server; omitted, it is not sent at all.
    route = respx.get(f"{BASE_URL}/api/v1/collection/plan").mock(
        return_value=httpx.Response(200, json=PLAN)
    )
    client.collection.plan(
        event_id="8f2a1c44-9b3e-4d1a-8f6c-2f0b7d9e5a31",
        analysis_goal="flood_mapping",
        required_detail="individual_structures",
    )
    assert route.calls[-1].request.url.params["required_detail"] == "individual_structures"
    client.collection.plan(
        event_id="8f2a1c44-9b3e-4d1a-8f6c-2f0b7d9e5a31", analysis_goal="flood_mapping"
    )
    assert "required_detail" not in route.calls[-1].request.url.params


@respx.mock
def test_plan_sends_event_timestamp(client):
    # OFF-1454: the event's time reaches the server, so same-day scenes are ordered by time.
    route = respx.get(f"{BASE_URL}/api/v1/collection/plan").mock(
        return_value=httpx.Response(200, json=PLAN)
    )
    client.collection.plan(
        event_id="8f2a1c44-9b3e-4d1a-8f6c-2f0b7d9e5a31",
        analysis_goal="damage_assessment",
        event_timestamp="2026-12-06T04:00:00Z",
    )
    assert route.calls[-1].request.url.params["event_timestamp"] == "2026-12-06T04:00:00Z"
    assert "event_date" not in route.calls[-1].request.url.params


@respx.mock
def test_priority_exposes_targets_through_the_nested_body(client):
    respx.get(f"{BASE_URL}/api/v1/collection/priority").mock(
        return_value=httpx.Response(200, json=PRIORITY)
    )
    res = client.collection.priority(top_n=2)
    # The convenience accessor must agree with the nested body it reads from.
    assert [t.event_id for t in res.targets] == [
        "8f2a1c44-9b3e-4d1a-8f6c-2f0b7d9e5a31",
        "2c9d5e10-7b6a-4f3e-9a1d-5e8c0b2f4a67",
    ]
    assert res.targets == res.priority.top_priorities
    # Counts are separate from the returned slice — "2 returned of 34 available" — and the
    # drops close the sum.
    assert res.priority.total_available == 34
    p = res.priority
    assert p.eligible_count + sum(p.excluded.values()) == p.total_available
    assert res.targets[1].spec_class == "coarse"
    assert res.targets[1].stage == "localized"


@respx.mock
def test_survey_reports_the_not_observable_side_too(client):
    respx.get(f"{BASE_URL}/api/v1/collection/observability").mock(
        return_value=httpx.Response(200, json=SURVEY)
    )
    res = client.collection.observability(sensor="sentinel-1")
    assert res.survey.observable_count == 4
    assert res.survey.not_observable_count == 30  # an exhaustive survey must show the misses
    assert [e.event_id for e in res.events] == ["8f2a1c44-9b3e-4d1a-8f6c-2f0b7d9e5a31"]
    assert res.events[0].plottable is True


@respx.mock
def test_passes_keeps_the_fields_that_qualify_the_window(client):
    respx.get(f"{BASE_URL}/api/v1/passes").mock(return_value=httpx.Response(200, json=PASSES))
    res = client.collection.passes(lat=26.6, lon=56.5)
    p = res.passes[0]
    assert p.peak_elevation_deg == 80.7
    # agile ⇒ the pass is an opportunity that must be TASKED, not a scheduled acquisition
    assert p.collection_mode == "agile"
    assert p.tle_age_days == 0.4
    assert res.retrieval_ok is True


@respx.mock
def test_passes_sends_as_of(client):
    # OFF-949: recompute as it stood at a past time — the SDK passes as_of through unchanged
    route = respx.get(f"{BASE_URL}/api/v1/passes").mock(return_value=httpx.Response(200, json=PASSES))
    client.collection.passes(lat=26.6, lon=56.5, as_of="2026-11-19T09:00:00Z")
    assert route.calls.last.request.url.params["as_of"] == "2026-11-19T09:00:00Z"
    client.collection.passes(lat=26.6, lon=56.5)
    assert "as_of" not in route.calls.last.request.url.params


@respx.mock
def test_passes_sends_point_conditions(client):
    """OFF-1599: conditions go out as ``|key=value``; a key that is not a condition is not sent."""
    from datetime import datetime, timezone

    route = respx.get(f"{BASE_URL}/api/v1/passes").mock(
        return_value=httpx.Response(200, json={"points": [], "delivery_terms": {"iceye": {"operator": "ICEYE"}}})
    )
    res = client.collection.passes(
        points=[
            {
                "id": "Q-05", "lat": 2.5, "lon": 73.3, "name": "ignored",
                "deadline": datetime(2026, 12, 14, 6, tzinfo=timezone.utc), "deadline_type": "delivery",
                "incidence_min": 20, "satellites": ["iceye", "umbra"],
            }
        ]
    )
    assert route.calls.last.request.url.params["points"] == (
        "Q-05:2.5,73.3|deadline=2026-12-14T06:00:00+00:00|deadline_type=delivery|incidence_min=20|satellites=iceye,umbra"
    )
    assert res.delivery_terms["iceye"]["operator"] == "ICEYE"


@respx.mock
def test_passes_sends_points(client):
    # OFF-971: several points in one call — serialised as "id:lat,lon;lat,lon", points[] read back
    body = {"points": [{"id": "Q-08", "total_passes": 3, "first_passes": [{"satellite": "SKYSAT-C12"}]}], "passes": []}
    route = respx.get(f"{BASE_URL}/api/v1/passes").mock(return_value=httpx.Response(200, json=body))
    res = client.collection.passes(points=[{"id": "Q-08", "lat": -2.19, "lon": -79.88}, (-0.74, -90.31)])
    assert route.calls.last.request.url.params["points"] == "Q-08:-2.19,-79.88;-0.74,-90.31"
    assert "lat" not in route.calls.last.request.url.params
    assert res.points[0]["id"] == "Q-08"
    assert res.points[0]["first_passes"][0]["satellite"] == "SKYSAT-C12"


@respx.mock
def test_standing_orders_list_and_create(client):
    respx.get(f"{BASE_URL}/api/v1/standing-orders").mock(
        return_value=httpx.Response(200, json=ORDERS)
    )
    listed = client.standing_orders.list()
    assert listed.orders[0].id == "o1"
    assert listed.limits["remaining"] == 4

    create = respx.post(f"{BASE_URL}/api/v1/standing-orders").mock(
        return_value=httpx.Response(200, json=ORDER_CREATED)
    )
    created = client.standing_orders.create(bbox=[55, 25, 57, 27], name="hormuz")
    assert created.order.id == "o1"
    # bbox travels as a JSON array in the body (not a comma string like the GET params).
    assert create.calls.last.request.read() == b'{"bbox":[55,25,57,27],"name":"hormuz"}'

    # The order joins the Watchlist; pausing and removing it go through that watch.
    assert created.watch_id == "w1"


def test_surfaces_without_an_app_counterpart_are_gone(client):
    # Retired in 1.0.0 (server side too): nothing in the app corresponds to them.
    assert not hasattr(client, "claims")
    for name in ("stats", "hotspots"):
        assert not hasattr(client.signals, name)
    for name in ("decision_package", "record_readout"):
        assert not hasattr(client.watches, name)
    for name in ("delete", "set_active"):
        assert not hasattr(client.standing_orders, name)


@respx.mock
def test_version_probe_needs_no_api_key(client):
    respx.get(f"{BASE_URL}/api/v1/version").mock(return_value=httpx.Response(200, json=VERSION))
    from offnadir_delta.resources.version import probe

    # The standalone probe constructs its own transport — checking which build is live
    # must not require a credential.
    assert probe(BASE_URL).version == "1.7.1"
    assert client.version.get().schema_hash == "3def58de7ed8"


def test_priority_types_vhr_held_for_location():
    """OFF-1283 added ``vhr_held_for_location`` to each target (bool) and to the body (count).
    Typed, not left in ``model_extra`` — a reader of ``targets`` must see it."""
    from offnadir_delta.models import PriorityResponse

    body = {
        "priority": {
            "total_available": 3,
            "eligible_count": 1,
            "vhr_held_for_location": 1,
            "top_priorities": [
                {"event_id": "e1", "spec_class": "vhr", "stage": "localized", "vhr_held_for_location": True}
            ],
        }
    }
    res = PriorityResponse.model_validate(body)
    assert res.priority.vhr_held_for_location == 1
    assert res.targets[0].vhr_held_for_location is True
    assert "vhr_held_for_location" not in (res.targets[0].model_extra or {})
    assert "vhr_held_for_location" not in (res.priority.model_extra or {})


@respx.mock
def test_plan_sends_as_of(client):
    # OFF-1810: plan from the scenes the catalogue had listed by then.
    route = respx.get(f"{BASE_URL}/api/v1/collection/plan").mock(
        return_value=httpx.Response(200, json=PLAN)
    )
    client.collection.plan(
        event_id="8f2a1c44-9b3e-4d1a-8f6c-2f0b7d9e5a31",
        analysis_goal="damage_assessment",
        as_of="2026-12-13T21:13:00Z",
    )
    assert route.calls[-1].request.url.params["as_of"] == "2026-12-13T21:13:00Z"
