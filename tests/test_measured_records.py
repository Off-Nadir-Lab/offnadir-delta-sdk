"""The four readers of measured records: night lights, SO2, quakes near facilities, cyclones.

What these pin down:

* each resource hits its own path and reads its own response key (the four share one base
  class, so a wrong constant would silently read an empty list);
* ``bbox`` / dates are sent the way the thermal reader sends them;
* a withheld page (plan without the event detail) keeps its ``None`` fields as ``None`` and
  says ``detail_withheld`` — ``None`` there means "not shown", not "unknown";
* forecast values stay under their ``forecast_*`` names;
* ``iterate`` follows the cursor, sync and async.
"""

import httpx
import pytest
import respx
from conftest import BASE_URL

from offnadir_delta import (
    CBandRadioInterference,
    CycloneExposure,
    FacilityHeatChange,
    NightlightAnomaly,
    QuakeExposure,
    So2Anomaly,
)

_BASE = {
    "detail_withheld": False,
    "recorded_at": "2026-10-07T03:00:00+00:00",
    "updated_at": "2026-10-07T09:00:00+00:00",
    "source_url": None,
    "related_events": [],
}

_ROWS = {
    "nightlight_anomalies": {
        **_BASE,
        "event_id": "ev-night",
        "measured_kind": "nightlight",
        "category": "nightlight_anomaly",
        "title": "Night lights over Example City at 41% of their usual level",
        "location": {"lat": 33.51, "lng": 36.29},
        "city": {"slug": "example", "name": "Example City", "country_code": "XX"},
        "night": "2026-10-06",
        "first_night": "2026-10-05",
        "nights": ["2026-10-05", "2026-10-06"],
        "ratio_to_usual": 0.412,
        "percent_of_usual": 41,
        "observed_share": 0.931,
        "baseline_nights": 18,
        "product": "VJ146A2_NRT",
        "granule": "VJ146A2_NRT.A2026279.h21v05.002.2026280054153.h5",
        "provisional": True,
    },
    "so2_anomalies": {
        **_BASE,
        "event_id": "ev-so2",
        "measured_kind": "so2",
        "category": "so2_anomaly",
        "title": "Elevated sulfur dioxide measured over Example volcano",
        "location": {"lat": 31.6, "lng": 130.65},
        "volcano": {"name": "Example", "lat": 31.6, "lng": 130.65},
        "sensed_at": "2026-10-07T04:59:07Z",
        "peak_du": 6.26,
        "background_du": 0.1,
        "background_spread_du": 0.56,
        "pixels_over": 35,
        "pixels_expected": 1.6,
        "pixels_near": 641,
        "granule": "S5P_NRTI_L2__SO2____20261007T045907.tif",
    },
    "facility_heat_changes": {
        **_BASE,
        "event_id": "ev-heat",
        "measured_kind": "facility_heat",
        "category": "facility_heat_change",
        "title": "Stronger heat than usual measured by Sentinel-2 near Example Refinery",
        "location": {"lat": 35.83, "lng": -0.31},
        "facility": {"entity_id": "c2d8", "name": "Example Refinery", "subtype": "refinery", "country": "DZ"},
        "place": None,
        "sensed_at": "2026-11-07T10:31:21.024Z",
        "scene_date": "2026-11-07",
        "scene_id": "S2B_30SYD_20261107_0_L2A",
        "platform": "sentinel-2b",
        "hot_pixels": 64,
        "radiance_sum": 1840211.5,
        "usual_radiance_sum": 401233.2,
        "ratio_to_usual": 4.6,
        "modified_z": 5.1,
        "background_cloud": 0.04,
        "firms_night": True,
        "first_scene_date": "2026-11-07",
        "scene_dates": ["2026-11-07"],
    },
    "c_band_radio_interference": {
        **_BASE,
        "event_id": "ev-rfi",
        "measured_kind": "c_band_rfi",
        "category": "c_band_interference",
        "title": "C-band radio interference recorded by Sentinel-1C at 44.48°N, 34.78°E",
        "location": {"lat": 44.48, "lng": 34.78},
        "scene_id": "S1C_IW_GRDH_1SDV_20261027T034754_20261027T034819_010065_014172",
        "platform": "Sentinel-1C",
        "orbit_state": "descending",
        "relative_orbit": 167,
        "absolute_orbit": 10065,
        "datatake": "Sentinel-1C:82290",
        "observed_from": "2026-10-27T03:48:09.644Z",
        "observed_to": "2026-10-27T03:48:20.670Z",
        "bursts_affected": 3,
        "bursts_total": 30,
        "subswaths": ["IW2"],
        "max_affected_lines_pct": 17.6,
        "mean_affected_lines_pct": 15,
        "threshold_pct": 10,
        "esa_mitigation": "TimeFrequency",
        "footprint": {"type": "MultiPolygon", "coordinates": [[[[35.5, 44.69], [34.2, 44.85], [34.13, 44.52], [35.5, 44.69]]]]},
        "place": None,
    },
    "quake_exposures": {
        **_BASE,
        "event_id": "ev-quake",
        "measured_kind": "quake_exposure",
        "category": "quake_exposure",
        "title": "M 5.6 - example — 18 km from Example Port",
        "location": {"lat": 38.12, "lng": 141.9},
        "source_url": "https://earthquake.usgs.gov/earthquakes/eventpage/us7000abcd",
        "earthquake": {
            "usgs_id": "us7000abcd",
            "magnitude": 5.6,
            "depth_km": 35.2,
            "epicentre": {"lat": 38.12, "lng": 141.9},
        },
        "radius_km": 50,
        "facilities": [
            {
                "entity_id": "e-1",
                "name": "Example Port",
                "subtype": "port_facility",
                "distance_km": 18.4,
            }
        ],
        "facilities_total": 1,
    },
    "cyclone_exposures": {
        **_BASE,
        "event_id": "ev-cyclone",
        "measured_kind": "cyclone_exposure",
        "category": "cyclone_exposure",
        "title": "Tropical Storm Example: 1 registered place inside its forecast wind radii",
        "location": {"lat": 22.1, "lng": -95.0},
        "source_url": "https://www.nhc.noaa.gov/text/MIATCPAT4.shtml",
        "storm": {"id": "al092026", "name": "Example", "classification": "TS"},
        "advisory": {"number": "002", "issued_at": "2026-10-07T03:00:00.000Z"},
        "centre": {"lat": 22.1, "lng": -95.0},
        "max_wind_kt": 40,
        "min_pressure_mb": 1003,
        "wind_radii_34kt_nm": None,
        "forecast_positions": [
            {"valid_at": "2026-10-07T12:00:00.000Z", "lat": 22.2, "lng": -94.2, "max_wind_kt": 45}
        ],
        "places_inside_now": [],
        "places_inside_now_count": 0,
        "places_inside_forecast": [
            {
                "entity_id": "p-1",
                "name": "Example Strait",
                "forecast_at": "2026-10-08T00:00:00.000Z",
            }
        ],
        "places_inside_forecast_count": 1,
    },
}

# resource attribute (also the response key), path, row model
_READERS = [
    ("nightlight_anomalies", "/api/v1/nightlight-anomalies", NightlightAnomaly),
    ("so2_anomalies", "/api/v1/so2-anomalies", So2Anomaly),
    ("quake_exposures", "/api/v1/quake-exposures", QuakeExposure),
    ("cyclone_exposures", "/api/v1/cyclone-exposures", CycloneExposure),
    ("facility_heat_changes", "/api/v1/facility-heat-changes", FacilityHeatChange),
    ("c_band_radio_interference", "/api/v1/c-band-radio-interference", CBandRadioInterference),
]


def _page(key, **meta):
    return {"meta": {"count": 1, "total_count": 1, "next_cursor": None, **meta}, key: [_ROWS[key]]}


@pytest.mark.parametrize("key,path,model", _READERS)
@respx.mock
def test_list_hits_its_own_path_and_reads_its_own_key(client, key, path, model):
    route = respx.get(f"{BASE_URL}{path}").mock(return_value=httpx.Response(200, json=_page(key)))
    res = getattr(client, key).list(
        bbox=[40, 45, 50, 52], start_date="2026-10-01", end_date="2026-10-07", limit=10
    )
    assert route.called
    assert dict(route.calls.last.request.url.params) == {
        "bbox": "40.0,45.0,50.0,52.0",
        "start_date": "2026-10-01",
        "end_date": "2026-10-07",
        "limit": "10",
    }
    rows = getattr(res, key)
    assert len(res) == 1 and isinstance(rows[0], model)
    assert rows[0].event_id == _ROWS[key]["event_id"]
    assert rows[0].measured_kind == _ROWS[key]["measured_kind"]
    assert rows[0].related_events == []


@pytest.mark.parametrize("key,path,model", _READERS)
@respx.mock
def test_iterate_follows_the_cursor(client, key, path, model):
    route = respx.get(f"{BASE_URL}{path}").mock(
        side_effect=[
            httpx.Response(200, json=_page(key, next_cursor="abc")),
            httpx.Response(200, json=_page(key)),
        ]
    )
    rows = list(getattr(client, key).iterate(start_date="2026-10-01", end_date="2026-10-07"))
    assert len(rows) == 2 and all(isinstance(r, model) for r in rows)
    assert dict(route.calls.last.request.url.params)["cursor"] == "abc"


@respx.mock
def test_the_values_arrive_typed(client):
    respx.get(f"{BASE_URL}/api/v1/nightlight-anomalies").mock(
        return_value=httpx.Response(200, json=_page("nightlight_anomalies"))
    )
    night = client.nightlight_anomalies.list().nightlight_anomalies[0]
    assert night.ratio_to_usual == 0.412 and night.percent_of_usual == 41
    assert night.nights == ["2026-10-05", "2026-10-06"] and night.provisional is True

    respx.get(f"{BASE_URL}/api/v1/so2-anomalies").mock(
        return_value=httpx.Response(200, json=_page("so2_anomalies"))
    )
    so2 = client.so2_anomalies.list().so2_anomalies[0]
    assert so2.peak_du == 6.26 and so2.pixels_over == 35 and so2.pixels_expected == 1.6

    respx.get(f"{BASE_URL}/api/v1/quake-exposures").mock(
        return_value=httpx.Response(200, json=_page("quake_exposures"))
    )
    quake = client.quake_exposures.list().quake_exposures[0]
    assert quake.earthquake["magnitude"] == 5.6 and quake.radius_km == 50
    assert quake.facilities[0]["distance_km"] == 18.4 and quake.facilities_total == 1


@respx.mock
def test_cyclone_keeps_now_and_forecast_apart(client):
    respx.get(f"{BASE_URL}/api/v1/cyclone-exposures").mock(
        return_value=httpx.Response(200, json=_page("cyclone_exposures"))
    )
    storm = client.cyclone_exposures.list().cyclone_exposures[0]
    # No 34-kt radii for the advisory time is None, not zeros.
    assert storm.wind_radii_34kt_nm is None
    assert storm.places_inside_now == [] and storm.places_inside_now_count == 0
    assert storm.places_inside_forecast[0]["forecast_at"] == "2026-10-08T00:00:00.000Z"
    assert storm.forecast_positions[0]["valid_at"] == "2026-10-07T12:00:00.000Z"


@respx.mock
def test_a_withheld_page_says_so_and_keeps_none(client):
    withheld = {
        "event_id": "ev-so2",
        "measured_kind": "so2",
        "category": "so2_anomaly",
        "detail_withheld": True,
        "title": "Elevated sulfur dioxide measured by satellite",
        "summary": None,
        "recorded_at": "2026-10-07T04:59:07+00:00",
        "location": {"lat": 31.6, "lng": 130.65},
        "source_url": None,
        "related_events": None,
        "volcano": None,
        "peak_du": None,
    }
    respx.get(f"{BASE_URL}/api/v1/so2-anomalies").mock(
        return_value=httpx.Response(
            200,
            json={
                "meta": {"detail_included": False, "detail_required_plan": "starter"},
                "so2_anomalies": [withheld],
            },
        )
    )
    page = client.so2_anomalies.list()
    row = page.so2_anomalies[0]
    assert page.meta["detail_required_plan"] == "starter"
    assert row.detail_withheld is True and row.volcano is None and row.peak_du is None
    # None = the plan withholds relations; an empty list would mean "none is stored".
    assert row.related_events is None
    assert row.location == {"lat": 31.6, "lng": 130.65}


@pytest.mark.parametrize("key,path,model", _READERS)
@respx.mock
async def test_async_list_and_iterate(aclient, key, path, model):
    respx.get(f"{BASE_URL}{path}").mock(
        side_effect=[
            httpx.Response(200, json=_page(key)),
            httpx.Response(200, json=_page(key, next_cursor="abc")),
            httpx.Response(200, json=_page(key)),
        ]
    )
    page = await getattr(aclient, key).list(limit=1)
    assert isinstance(getattr(page, key)[0], model)
    rows = [r async for r in getattr(aclient, key).iterate()]
    assert len(rows) == 2


# 2026-10-08 (3.2.0): the night-light reader also lists every monitored city, anomaly or not —
# what the "Night lights" marks on the map show.
_NIGHT = {
    "night": "2026-10-06",
    "ratio_to_usual": 0.97,
    "percent_of_usual": 97,
    "observed_share": 0.93,
    "below": False,
    "provisional": True,
}
_CITY = {
    "slug": "example",
    "name": "Example City",
    "country_code": "XX",
    "lat": 33.51,
    "lng": 36.29,
}
_NIGHT_URL = f"{BASE_URL}/api/v1/nightlight-anomalies"
_CITIES = [
    {
        **_CITY,
        "status": "below",
        "reason": None,
        "detail_withheld": False,
        "baseline_nights": 30,
        "level": {**_NIGHT, "ratio_to_usual": 0.41, "percent_of_usual": 41, "below": True},
        "nights": [
            {**_NIGHT, "ratio_to_usual": 0.41, "percent_of_usual": 41, "below": True},
            {**_NIGHT, "night": "2026-10-05", "ratio_to_usual": None, "percent_of_usual": None},
        ],
    },
    {
        **_CITY,
        "slug": "other",
        "name": "Other City",
        "status": "not_judged",
        "reason": "not_observed",
        "detail_withheld": False,
        "baseline_nights": 4,
        "level": None,
        "nights": [],
    },
]


@respx.mock
def test_the_night_light_page_lists_every_monitored_city(client):
    from offnadir_delta import NightlightCity

    meta = {"count": 2, "below_count": 1}
    page = {**_page("nightlight_anomalies", cities=meta), "cities": _CITIES}
    respx.get(_NIGHT_URL).mock(return_value=httpx.Response(200, json=page))
    res = client.nightlight_anomalies.list()
    assert [type(c) for c in res.cities] == [NightlightCity, NightlightCity]
    assert [c.slug for c in res.below] == ["example"]
    assert res.cities[0].level["percent_of_usual"] == 41
    # A night that was not judged has no ratio — None, never 0.
    assert res.cities[0].nights[1]["ratio_to_usual"] is None
    other = res.cities[1]
    assert (other.status, other.reason, other.level) == ("not_judged", "not_observed", None)
    assert res.meta["cities"]["below_count"] == 1


@respx.mock
def test_withheld_cities_are_listed_without_a_level(client):
    withheld = [
        {
            **_CITY,
            "status": None,
            "reason": None,
            "detail_withheld": True,
            "baseline_nights": None,
            "level": None,
            "nights": None,
        }
    ]
    page = {**_page("nightlight_anomalies", detail_included=False), "cities": withheld}
    respx.get(_NIGHT_URL).mock(return_value=httpx.Response(200, json=page))
    res = client.nightlight_anomalies.list()
    city = res.cities[0]
    assert city.name == "Example City" and city.detail_withheld is True
    assert (city.status, city.level, city.nights) == (None, None, None)
    assert res.below == []
