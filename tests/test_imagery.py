"""imagery.search types every scene field the server returns.

The fields are the scenes[] of /api/v1/imagery in src/lib/api/restEndpoints.ts.
"""

import httpx
import respx
from conftest import BASE_URL


@respx.mock
def test_scene_types_the_box_cloud_orbit_and_license(client):
    scene = {
        "id": "S2A_36UUA_20260710_0_L2A",
        "collection": "sentinel-2-l2a",
        "datetime": "2026-07-10T08:56:21Z",
        "cloud_cover": 42.0,
        "aoi_cloud_cover": 3.5,
        "orbit_state": "descending",
        "license": {
            "name": "Copernicus Sentinel Data Terms",
            "url": "https://sentinels.copernicus.eu/",
            "credit": "Copernicus Sentinel data 2026",
            "credit_if_modified": "Contains modified Copernicus Sentinel data 2026",
        },
    }
    respx.get(f"{BASE_URL}/api/v1/imagery").mock(
        return_value=httpx.Response(200, json={"meta": {"count": 1}, "scenes": [scene]})
    )
    s = client.imagery.search(bbox=[0, 0, 1, 1]).scenes[0]
    assert s.cloud_cover == 42.0
    assert s.aoi_cloud_cover == 3.5
    assert s.orbit_state == "descending"
    assert s.license is not None and s.license["credit"] == "Copernicus Sentinel data 2026"
    assert not (s.model_extra or {}), "every field the server sends for a scene has a type"


@respx.mock
def test_scene_box_cloud_is_none_when_not_measured(client):
    respx.get(f"{BASE_URL}/api/v1/imagery").mock(
        return_value=httpx.Response(
            200,
            json={
                "meta": {"count": 1},
                "scenes": [{"id": "x", "cloud_cover": 10.0, "aoi_cloud_cover": None}],
            },
        )
    )
    s = client.imagery.search(bbox=[0, 0, 1, 1]).scenes[0]
    assert s.aoi_cloud_cover is None
    assert s.license is None


@respx.mock
def test_event_points_are_sent_as_id_lat_lon_and_the_answers_are_typed(client):
    """OFF-1027: several places in one search — ``event_points`` goes out as ``id:lat,lon;...``."""
    route = respx.get(f"{BASE_URL}/api/v1/imagery").mock(
        return_value=httpx.Response(
            200,
            json={
                "meta": {
                    "count": 1,
                    "points": [
                        {"id": "Norfolk", "lat": 36.85, "lon": -76.29, "scenes_covering": 1,
                         "local_cloud_measured": 1, "clearest_scene_id": "S2A_18SVH_20261124_0_L2A",
                         "clearest_datetime": "2026-11-24T15:50:00Z", "clearest_cloud_cover": 2.0,
                         "clearest_cloud_basis": "local"},
                    ],
                    "point_cloud_box_half_km": 5,
                },
                "scenes": [{"id": "S2A_18SVH_20261124_0_L2A",
                            "point_coverage": [{"id": "Norfolk", "covers": True, "local_cloud_cover": 2.0},
                                               {"id": "p2", "covers": False, "local_cloud_cover": None}]}],
            },
        )
    )
    r = client.imagery.search(
        bbox=[-76.6, 36.7, -74.8, 39.1],
        event_points=[{"id": "Norfolk", "lat": 36.85, "lon": -76.29}, (38.94, -74.91)],
    )
    assert route.calls.last.request.url.params["event_points"] == "Norfolk:36.85,-76.29;38.94,-74.91"
    assert r.meta.points is not None and r.meta.points[0]["clearest_cloud_basis"] == "local"
    assert r.meta.point_cloud_box_half_km == 5
    s = r.scenes[0]
    assert s.point_coverage is not None and s.point_coverage[1]["covers"] is False
    assert not (s.model_extra or {})


@respx.mock
def test_event_points_string_from_the_mcp_handoff_is_sent_as_is(client):
    route = respx.get(f"{BASE_URL}/api/v1/imagery").mock(
        return_value=httpx.Response(200, json={"meta": {"count": 0}, "scenes": []})
    )
    client.imagery.search(bbox=[0, 0, 1, 1], event_points="a:0.5,0.5")
    assert route.calls.last.request.url.params["event_points"] == "a:0.5,0.5"


@respx.mock
def test_search_sends_as_of_and_types_the_replay(client):
    # OFF-1810: the scenes the catalogue had listed by a past time.
    route = respx.get(f"{BASE_URL}/api/v1/imagery").mock(
        return_value=httpx.Response(
            200,
            json={
                "meta": {
                    "count": 1,
                    "as_of": "2026-12-13T21:13:00.000Z",
                    "as_of_note": "note",
                    "as_of_scenes": {"not_yet_catalogued": 2, "catalogue_time_unknown": 0},
                },
                "scenes": [{"id": "x", "catalogued_at": "2026-12-13T08:00:00.000Z"}],
            },
        )
    )
    r = client.imagery.search(bbox=[0, 0, 1, 1], as_of="2026-12-13T21:13:00Z")
    assert route.calls[-1].request.url.params["as_of"] == "2026-12-13T21:13:00Z"
    assert r.meta.as_of_scenes == {"not_yet_catalogued": 2, "catalogue_time_unknown": 0}
    assert r.scenes[0].catalogued_at == "2026-12-13T08:00:00.000Z"
