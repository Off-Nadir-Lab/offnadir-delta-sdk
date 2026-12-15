"""Terrain elevation over the SDK.

`/api/v1/elevation` shipped on the REST and MCP surfaces but had no SDK resource at all,
so a Python caller had to hand-roll the request — the same drift that
`test_collection.py` was written for.

What the assertions here are actually protecting:

* the **three shapes** (point / bbox / polygon) reach the right HTTP method and path, and
  the polygon goes in a body because a ring does not fit in a query string;
* `covered=False` stays `None` metres. Turning open water into 0 m is the single worst
  thing this endpoint could do, and it is one careless `or 0` away;
* `.point` and `.stats` return `None` for the wrong mode rather than mis-parsing, so
  reading the wrong accessor fails visibly.
"""

import httpx
import respx
from conftest import BASE_URL

_POINT_JSON = {
    "mode": "point",
    "elevation": {
        "lat": 44.9695,
        "lon": 24.3636,
        "elevation_m": 260.0,
        "covered": True,
        "model": "copernicus-dem-glo-30",
        "surface_type": "dsm",
        "resolution_m": 30,
        "attribution": "Copernicus WorldDEM-30 ...",
        "model_note": "Copernicus DEM GLO-30: a SURFACE model ...",
    },
    "attribution": "Copernicus WorldDEM-30 ...",
}

_OCEAN_JSON = {
    "mode": "point",
    "elevation": {
        "lat": 30.0,
        "lon": -40.0,
        "elevation_m": None,
        "covered": False,
        "surface_type": "dsm",
    },
}

_BBOX_JSON = {
    "mode": "bbox",
    "elevation": {
        "bbox": [24.24, 44.93, 24.48, 45.01],
        "min_m": 187.1,
        "max_m": 540.4,
        "mean_m": 316.0,
        "median_m": 300.2,
        "p10_m": 220.0,
        "p90_m": 430.0,
        "relief_m": 353.3,
        "samples": 22016,
        "sample_spacing_m": 30,
        "downsampled": False,
        "tiles_read": 1,
        "tiles_missing": 0,
        "surface_type": "dsm",
        "measured_over": "bbox",
    },
}

_POLYGON_JSON = {
    "mode": "polygon",
    "elevation": {
        "min_m": 190.0,
        "max_m": 520.0,
        "relief_m": 330.0,
        "samples": 11008,
        "downsampled": False,
        "tiles_missing": 0,
        "surface_type": "dsm",
        "measured_over": "polygon_interior",
        "polygon_vertices": 4,
    },
}


@respx.mock
def test_point_lookup(client):
    route = respx.get(f"{BASE_URL}/api/v1/elevation").mock(
        return_value=httpx.Response(200, json=_POINT_JSON)
    )

    result = client.elevation.point(44.9695, 24.3636)

    assert result.mode == "point"
    assert result.point.elevation_m == 260.0
    assert result.point.covered is True
    # A surface model is not bare ground, and the caller has to be able to see that.
    assert result.point.surface_type == "dsm"
    # Reading the wrong accessor must give nothing, not a mis-parsed object.
    assert result.stats is None

    request = route.calls[0].request
    assert request.url.params["lat"] == "44.9695"
    assert request.url.params["lon"] == "24.3636"


@respx.mock
def test_open_water_is_absence_not_zero(client):
    respx.get(f"{BASE_URL}/api/v1/elevation").mock(
        return_value=httpx.Response(200, json=_OCEAN_JSON)
    )

    result = client.elevation.point(30.0, -40.0)

    assert result.point.covered is False
    assert result.point.elevation_m is None  # NOT 0.0


@respx.mock
def test_area_lookup_encodes_bbox(client):
    route = respx.get(f"{BASE_URL}/api/v1/elevation").mock(
        return_value=httpx.Response(200, json=_BBOX_JSON)
    )

    result = client.elevation.area([24.24, 44.93, 24.48, 45.01])

    stats = result.stats
    # relief_m is what governs SAR layover/shadow severity — the reason this endpoint exists.
    assert stats.relief_m == 353.3
    assert stats.downsampled is False
    assert stats.measured_over == "bbox"
    assert result.point is None

    assert route.calls[0].request.url.params["bbox"] == "24.24,44.93,24.48,45.01"


@respx.mock
def test_polygon_goes_in_a_body_and_says_what_it_measured(client):
    route = respx.post(f"{BASE_URL}/api/v1/elevation").mock(
        return_value=httpx.Response(200, json=_POLYGON_JSON)
    )

    ring = [[24.3, 44.9], [24.4, 44.9], [24.4, 45.0], [24.3, 44.9]]
    result = client.elevation.polygon(ring)

    # Statistics over the ring interior, not its bounding box — reporting one as the other
    # is the overstatement the server-side runner names explicitly.
    assert result.stats.measured_over == "polygon_interior"
    assert result.stats.polygon_vertices == 4

    import json as _json

    body = _json.loads(route.calls[0].request.content)
    assert body["polygon"][0] == [24.3, 44.9]
    assert len(body["polygon"]) == 4


@respx.mock
def test_callable_alias(client):
    respx.get(f"{BASE_URL}/api/v1/elevation").mock(
        return_value=httpx.Response(200, json=_POINT_JSON)
    )
    assert client.elevation(lat=44.9695, lon=24.3636).point.elevation_m == 260.0
