"""Thermal anomalies (added 2026-10-06).

``thermal_anomalies.list`` and ``signals.list(categories=["thermal_anomaly"])``.

What these assertions protect:

* the call reaches ``GET /api/v1/thermal-anomalies`` with the window and bbox as given;
* the measurement survives the model — strength, the earlier level, and ``linked_events`` being
  ``None`` (the plan withholds relations) rather than an empty list (no report is linked);
* the measured category reaches the signals query, and ``measured`` survives on the signal;
* ``origin`` (retired in 3.0.0) is no longer an argument.
"""

import httpx
import pytest
import respx
from conftest import BASE_URL

_PAGE = {
    "meta": {
        "start_date": "2026-10-01",
        "end_date": "2026-10-06",
        "count": 1,
        "total_count": 1,
        "next_cursor": None,
        "linked_events_included": False,
        "definition": {"min_frp_mw": 10, "times_baseline": 5, "baseline_days": 21},
    },
    "thermal_anomalies": [
        {
            "event_id": "74f78cdb-da10-4c90-80f0-f069c7b42ab6",
            "title": "Anomalous heat source detected at Example Refinery",
            "detected_at": "2026-10-02T00:35:00+00:00",
            "location": {"lat": 48.4952, "lng": 44.6236},
            "facility": {
                "entity_id": "ee40f707",
                "name": "Example Refinery",
                "subtype": "refinery_energy",
            },
            "distance_m": 226,
            "frp_mw": 20.76,
            "baseline_max_mw": 0.62,
            "times_baseline": 33,
            "satellite": "NOAA-20",
            "satellites": ["Suomi NPP", "NOAA-20"],
            "confidence": "nominal",
            "overpass": "night",
            "severity": {"score": None, "band": None},
            "linked_events": None,
        }
    ],
}


@respx.mock
def test_list_sends_the_window_and_keeps_the_measurement(client):
    route = respx.get(f"{BASE_URL}/api/v1/thermal-anomalies").mock(
        return_value=httpx.Response(200, json=_PAGE)
    )
    res = client.thermal_anomalies.list(
        bbox=[40, 45, 50, 52], start_date="2026-10-01", end_date="2026-10-06"
    )
    assert route.called
    params = dict(route.calls.last.request.url.params)
    assert params == {
        "bbox": "40.0,45.0,50.0,52.0",
        "start_date": "2026-10-01",
        "end_date": "2026-10-06",
    }
    assert len(res) == 1
    row = res.thermal_anomalies[0]
    assert row.frp_mw == 20.76 and row.baseline_max_mw == 0.62 and row.times_baseline == 33
    # None = the plan withholds relations; an empty list would mean "no report is linked".
    assert row.linked_events is None
    assert row.severity == {"score": None, "band": None}


@respx.mock
def test_iterate_follows_the_cursor(client):
    first = {**_PAGE, "meta": {**_PAGE["meta"], "next_cursor": "abc"}}
    route = respx.get(f"{BASE_URL}/api/v1/thermal-anomalies").mock(
        side_effect=[httpx.Response(200, json=first), httpx.Response(200, json=_PAGE)]
    )
    rows = list(client.thermal_anomalies.iterate(start_date="2026-10-01", end_date="2026-10-06"))
    assert len(rows) == 2
    assert dict(route.calls.last.request.url.params)["cursor"] == "abc"


@respx.mock
def test_signals_measured_category_is_sent_and_measured_survives(client):
    # 3.0.0: ``origin`` was retired; a measured event is selected by its own category.
    route = respx.get(f"{BASE_URL}/api/v1/signals").mock(
        return_value=httpx.Response(
            200,
            json={
                "meta": {},
                "signals": [{"id": "74f78cdb", "measured": True, "category": "thermal_anomaly"}],
            },
        )
    )
    page = client.signals.list(categories=["thermal_anomaly"])
    assert dict(route.calls.last.request.url.params)["categories"] == "thermal_anomaly"
    assert page.signals[0].measured is True


def test_signals_list_no_longer_takes_origin(client):
    with pytest.raises(TypeError):
        client.signals.list(origin="measured")  # type: ignore[call-arg]
