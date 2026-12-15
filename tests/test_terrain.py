"""Terrain-derived analysis over the SDK, and the monitoring resource beside it.

Both were added on 2026-08-14 when the rule was stated: the SDK is kept level with the REST
and MCP surfaces, in the same change. `/api/v1/terrain` shipped that morning on three of
four surfaces; `/api/v1/monitoring` had been reachable over REST and MCP for weeks with no
Python method at all.

What these assertions actually protect:

* the two operations reach the right query shape — `sar_geometry` is useless if the bbox is
  not serialised the way the route parses it;
* **incidence and look direction are never defaulted.** They change the answer (measured on
  one volcanic flank: 2.6% layover looking west against 0.7% looking east at the same 35°),
  so a default would quietly answer about a geometry the caller did not ask about;
* a blocked line of sight keeps its blocker, because "blocked" without "by what, where" is
  not an answer anyone can act on.
"""

import json

import httpx
import respx
from conftest import BASE_URL

_SAR_JSON = {
    "operation": "sar_geometry",
    "sar_geometry": {
        "bbox": [138.70, 35.34, 138.76, 35.38],
        "incidence_deg": 35,
        "look_azimuth_deg": 270,
        "layover_fraction": 0.026,
        "shadow_fraction": 0.0,
        "foreshortening_fraction": 0.517,
        "usable_fraction": 0.457,
        "mean_local_incidence_deg": 32.7,
        "samples": 30388,
        "sample_spacing_m": 31,
        "attribution": "Copernicus ...",
    },
    "interpretation": "3% of the area is in layover ...",
    "attribution": "Copernicus ...",
}

_PROFILE_JSON = {
    "operation": "profile",
    "profile": {
        "from": {"lat": 35.3604, "lon": 138.7271, "elevation_m": 3756.2},
        "to": {"lat": 35.5171, "lon": 138.7519, "elevation_m": 831.0},
        "distance_m": 17588,
        "sample_spacing_m": 34,
        "samples": [{"distance_m": 0, "elevation_m": 3756.2}],
        "line_of_sight": {
            "clear": False,
            "blocked_at_m": 344,
            "blocking_elevation_m": 3719.3,
            "worst_clearance_m": 62.7,
            "observer_height_m": 2,
            "target_height_m": 2,
            "end_guard_m": 34,
        },
    },
    "interpretation": "Line of sight is BLOCKED ...",
    "attribution": "Copernicus ...",
}


@respx.mock
def test_sar_geometry_sends_the_geometry_and_parses_the_fractions(client):
    route = respx.get(f"{BASE_URL}/api/v1/terrain").mock(
        return_value=httpx.Response(200, json=_SAR_JSON)
    )

    result = client.terrain.sar_geometry(
        [138.70, 35.34, 138.76, 35.38], incidence_deg=35, look_azimuth_deg=270
    )

    g = result.sar_geometry
    assert g.layover_fraction == 0.026
    assert g.mean_local_incidence_deg == 32.7
    # The spacing is part of the answer: a coarser grid reads flatter, so more observable.
    assert g.sample_spacing_m == 31
    assert result.profile is None

    params = route.calls[0].request.url.params
    assert params["operation"] == "sar_geometry"
    assert params["bbox"] == "138.7,35.34,138.76,35.38"
    assert params["incidence_deg"] == "35"
    assert params["look_azimuth_deg"] == "270"


def test_geometry_is_required_not_defaulted(client):
    # A default would pick a look direction and present the result as "the" geometry. Python's
    # own signature is the guard: both are keyword-only and have no default.
    import inspect

    sig = inspect.signature(client.terrain.sar_geometry)
    for name in ("incidence_deg", "look_azimuth_deg"):
        assert sig.parameters[name].default is inspect.Parameter.empty


@respx.mock
def test_profile_keeps_the_blocker(client):
    route = respx.get(f"{BASE_URL}/api/v1/terrain").mock(
        return_value=httpx.Response(200, json=_PROFILE_JSON)
    )

    result = client.terrain.profile(35.3604, 138.7271, 35.5171, 138.7519)

    los = result.profile.line_of_sight
    assert los.clear is False
    # "Blocked" alone is not actionable; where and by how much is.
    assert los.blocked_at_m == 344
    assert los.blocking_elevation_m == 3719.3
    assert los.worst_clearance_m == 62.7
    assert result.sar_geometry is None

    params = route.calls[0].request.url.params
    assert params["operation"] == "profile"
    assert params["to_lat"] == "35.5171"
    # Not sent unless asked for — the server's 2 m default is the single source for it.
    assert "observer_height_m" not in params


@respx.mock
def test_profile_sends_a_mast_height_when_given(client):
    route = respx.get(f"{BASE_URL}/api/v1/terrain").mock(
        return_value=httpx.Response(200, json=_PROFILE_JSON)
    )
    client.terrain.profile(35.36, 138.72, 35.51, 138.75, observer_height_m=30)
    assert route.calls[0].request.url.params["observer_height_m"] == "30"


@respx.mock
def test_monitoring_list_and_create(client):
    listed = {
        "meta": {"count": 1},
        "areas": [{"id": "a1", "name": "Berth 4", "metric": "ndwi", "latest_value": 0.31}],
    }
    respx.get(f"{BASE_URL}/api/v1/monitoring").mock(
        return_value=httpx.Response(200, json=listed)
    )
    areas = client.monitoring.list()
    assert len(areas) == 1
    assert next(iter(areas)).metric == "ndwi"

    created = {"meta": {}, "area": {"id": "a2", "metric": "ndvi", "start_date": "2015-06-27"}}
    route = respx.post(f"{BASE_URL}/api/v1/monitoring").mock(
        return_value=httpx.Response(200, json=created)
    )
    result = client.monitoring.create(
        [1, 2, 3, 4], "ndvi", name="Field", start_date="2010-01-01"
    )
    assert result.area.id == "a2"
    body = json.loads(route.calls[0].request.content)
    assert body == {
        "bbox": [1, 2, 3, 4],
        "metric": "ndvi",
        "name": "Field",
        "start_date": "2010-01-01",
    }
    # The server clamps an unreachable start date to the archive; the SDK sends what was asked
    # and lets it, rather than second-guessing the archive here.
    assert result.area.start_date == "2015-06-27"


@respx.mock
def test_monitoring_get_unwraps_the_area(client):
    respx.get(f"{BASE_URL}/api/v1/monitoring/a1").mock(
        return_value=httpx.Response(
            200,
            json={"area": {"id": "a1", "measurements": [{"date": "2026-08-01", "value": 0.4}]}},
        )
    )
    area = client.monitoring.get("a1")
    assert area.id == "a1"
    assert area.measurements[0]["value"] == 0.4
