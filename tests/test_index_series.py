"""Index series and ship detection over the SDK.

Both shipped on the API and MCP on 2026-08-14; the SDK went out in the same change because the
rule says so. Before that, the index series existed only inside the in-app Analyst and ship
detection only behind session-cookie auth — implemented, priced, and unreachable from Python.

What these assertions protect is not the happy path but the honesty of the result:

* ``estimate_only`` is a DIFFERENT call from measuring, and it must be the one that goes out when
  the caller asked what something costs;
* ``skipped`` and ``notes`` survive parsing. A series with the caveats stripped reads as complete
  when it is a sample;
* ``caveats`` survives parsing on a detection. "14 vessels" without "the land mask was
  unavailable" is a different claim from the one the server made.
"""

import json

import httpx
import respx
from conftest import BASE_URL

_ESTIMATE_JSON = {
    "summary": "41 Sentinel-2 scene(s) match spanning 2016-04-12 to 2026-07-28. ...",
    "estimate": {
        "index": "ndvi",
        "collection": "sentinel-2-l2a",
        "bbox": [67.64, 33.31, 67.74, 33.84],
        "requested_range": {"start": "2015-06-27", "end": "2026-08-01"},
        "archive_start": "2015-06-27",
        "clamped_to_archive": True,
        "scenes_found": 322,
        "scenes_examined": 100,
        "scenes_measurable": 24,
        "truncated": True,
        "candidate_date_span": {"first": "2023-02-06", "last": "2026-07-25"},
        "max_cloud_cover": 30,
        "estimated_tokens": 12,
        "per_scene_tokens": 0.5,
        "notes": [
            "Sentinel-2 begins 2015-06-27; ...",
            "322 scenes match but only the 24 most recent are measured ...",
            "Only the newest 100 of those 322 were examined ...",
        ],
        "attribution": "Contains modified Copernicus Sentinel data ...",
    },
    "charged": False,
}

_SERIES_JSON = {
    "summary": "Measured NDVI over 3 scene(s) of 5 found. ...",
    "series": {
        "index": "ndvi",
        "collection": "sentinel-2-l2a",
        "samples": [
            {"date": "2020-06-02", "sceneId": "S2A_1", "mean": 0.21, "median": 0.2, "count": 4096},
            {"date": "2023-06-11", "sceneId": "S2A_2", "mean": 0.34, "median": 0.33, "count": 4096},
            {"date": "2026-06-08", "sceneId": "S2A_3", "mean": 0.41, "median": 0.4, "count": 4096},
        ],
        "skipped": [{"sceneId": "S2A_4", "date": "2021-07-01", "reason": "statistics read failed"}],
        "scenes_found": 5,
        "scenes_examined": 5,
        "scenes_measured": 3,
        "clamped_to_archive": False,
        "trend": {
            "first": {"date": "2020-06-02", "mean": 0.21},
            "last": {"date": "2026-06-08", "mean": 0.41},
            "change": 0.2,
            "direction": "increase",
            "basis": "first_and_last_measured_scene",
        },
        "notes": [],
        "attribution": "Contains modified Copernicus Sentinel data ...",
    },
    "meta": {"tokens": {"charged": 1.5, "remaining": 98.5}},
}


@respx.mock
def test_estimate_is_a_separate_free_call(client):
    route = respx.post(f"{BASE_URL}/api/v1/index-series").mock(
        return_value=httpx.Response(200, json=_ESTIMATE_JSON)
    )

    result = client.index_series.estimate(
        "ndvi", "2013-01-01", "2026-08-01", bbox=[67.64, 33.31, 67.74, 33.84]
    )

    assert result.charged is False
    # The catalog's total, not the page that was read. Conflating them is how a caller asking about
    # 2013 gets told the data starts in 2023.
    assert result.estimate.scenes_found == 322
    assert result.estimate.scenes_examined == 100
    assert result.estimate.scenes_measurable == 24
    # The caveats a caller must relay: the archive floor, that this is a sample, and that the
    # earliest date shown is the edge of a page rather than the edge of the archive.
    assert result.estimate.clamped_to_archive is True
    assert result.estimate.truncated is True
    assert len(result.estimate.notes) == 3

    body = json.loads(route.calls[0].request.content)
    assert body["estimate_only"] is True


@respx.mock
def test_measuring_does_not_send_estimate_only(client):
    route = respx.post(f"{BASE_URL}/api/v1/index-series").mock(
        return_value=httpx.Response(200, json=_SERIES_JSON)
    )

    result = client.index_series.measure(
        "ndvi", "2020-01-01", "2026-08-01", polygon=[[67.6, 33.3], [67.7, 33.3], [67.7, 33.4]]
    )

    assert result.series.scenes_measured == 3
    # Unread scenes are part of the answer. Dropping them turns a sample into an implied whole.
    assert result.series.skipped[0].reason == "statistics read failed"
    assert result.series.trend.basis == "first_and_last_measured_scene"
    assert len(result.series) == 3
    assert [s.date for s in result.series] == ["2020-06-02", "2023-06-11", "2026-06-08"]

    body = json.loads(route.calls[0].request.content)
    assert "estimate_only" not in body
    assert body["polygon"] == [[67.6, 33.3], [67.7, 33.3], [67.7, 33.4]]


@respx.mock
def test_ship_detection_keeps_the_caveats_with_the_count(client):
    route = respx.post(f"{BASE_URL}/api/v1/ships").mock(
        return_value=httpx.Response(
            200,
            json={
                "summary": "14 vessel-like target(s) detected ...",
                "count": 14,
                "ships": {"type": "FeatureCollection", "features": []},
                "caveats": [
                    "The land mask was unavailable, so this is not a count with land excluded ...",
                    "The scene covers 71% of the requested area; ...",
                ],
                "scene": {
                    "collection": "sentinel-1-grd",
                    "item_id": "S1A_IW_1",
                    "bbox": [1, 2, 3, 4],
                },
                "processing": {"resolved_algorithm_version": "v3", "sea_ratio": 0.62},
                "meta": {"tokens": {"charged": 5}},
            },
        )
    )

    result = client.ships.detect(
        "sentinel-1-grd", "S1A_IW_1", bbox=[37.79, 44.69, 37.83, 44.72]
    )

    assert result.count == 14
    # "14" without these two sentences is a different claim from the one the server made.
    assert len(result.caveats) == 2
    assert "land mask was unavailable" in result.caveats[0]
    assert result.scene.item_id == "S1A_IW_1"

    body = json.loads(route.calls[0].request.content)
    assert body["collection"] == "sentinel-1-grd"
    assert body["bbox"] == [37.79, 44.69, 37.83, 44.72]
    # Not sent unless asked for — the server's 'auto' is the single source for the default.
    assert "algorithm_version" not in body


@respx.mock
def test_ships_is_callable_directly(client):
    respx.post(f"{BASE_URL}/api/v1/ships").mock(
        return_value=httpx.Response(200, json={"count": 0, "caveats": []})
    )
    result = client.ships("sentinel-1-grd", "S1A_IW_2", bbox=[1, 2, 3, 4])
    assert result.count == 0
