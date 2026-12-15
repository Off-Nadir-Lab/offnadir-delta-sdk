"""The verify-by-satellite card over the SDK (OFF-843).

What these assertions protect:

* ``get()`` sends exactly the declared parameters — the server refuses anything else with 400;
* ``time`` is omitted when not given (it changes how an image on the event day is placed);
* the card reads back its images, the stable statement codes and the credits to print.
"""

import httpx
import respx
from conftest import BASE_URL

PATH = f"{BASE_URL}/api/v1/verify-card"

CARD = {
    "card": {
        "version": 1,
        "point": {"lat": 34.045, "lon": -118.53},
        "event_date": "2025-01-07",
        "event_time": None,
        "box_km": 5,
        "images": {
            "before": {
                "side": "before",
                "scene_id": "S2A_11SLT_20250102_0_L2A",
                "days_from_event": -5,
                "cloud_over_box_pct": 0,
                "clear": True,
                "chip_url": "https://offnadir-delta.com/api/public/verify-card/chip?x",
                "credit": "Contains modified Copernicus Sentinel data 2025",
            },
            "after": None,
        },
        "radar": {
            "collection": "sentinel-1-grd",
            "has_before": True,
            "has_after": False,
            "pair_status": None,
        },
        "can_say": [{"code": "optical_before", "text": "A Sentinel-2 image from 2025-01-02 ..."}],
        "cannot_say": [{"code": "resolution", "text": "Sentinel-2 pixels are 10 m wide ..."}],
        "credits": ["Contains modified Copernicus Sentinel data 2025"],
    },
    "meta": {"tokens": {"charged": 4, "remaining": 96}},
}


@respx.mock
def test_get_sends_the_declared_parameters_only(client):
    route = respx.get(PATH).mock(return_value=httpx.Response(200, json=CARD))
    result = client.verify_card.get(lat=34.045, lon=-118.53, date="2025-01-07")
    params = dict(route.calls[0].request.url.params)
    assert params == {"lat": "34.045", "lon": "-118.53", "date": "2025-01-07"}
    assert result.card.images.before is not None
    assert result.card.images.before.clear is True
    assert result.card.images.after is None
    assert [s.code for s in result.card.cannot_say] == ["resolution"]
    assert result.card.credits == ["Contains modified Copernicus Sentinel data 2025"]
    assert result.meta.tokens is not None
    assert result.meta.tokens.charged == 4


@respx.mock
def test_get_passes_time_when_given(client):
    route = respx.get(PATH).mock(return_value=httpx.Response(200, json=CARD))
    client.verify_card.get(lat=1, lon=2, date="2025-01-07", time="2025-01-07T18:30:00Z")
    assert route.calls[0].request.url.params["time"] == "2025-01-07T18:30:00Z"


@respx.mock
async def test_async_get(aclient):
    respx.get(PATH).mock(return_value=httpx.Response(200, json=CARD))
    result = await aclient.verify_card.get(lat=34.045, lon=-118.53, date="2025-01-07")
    assert result.card.radar is not None
    assert result.card.radar.has_before is True
