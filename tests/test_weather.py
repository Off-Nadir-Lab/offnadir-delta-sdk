import httpx
import respx
from conftest import API_KEY, BASE_URL

_WEATHER_JSON = {
    "meta": {
        "lat": 48.85,
        "lon": 2.35,
        "start_date": "2026-07-15",
        "end_date": "2026-07-22",
        "source": "forecast",
        "timezone": "Europe/Paris",
        "tokens": {"charged": 1, "remaining": 9990},
    },
    "weather": {
        "days": [
            {
                "date": "2026-07-15",
                "overpass_cloud_cover_pct": 18,
                "daytime_cloud_cover_min_pct": 5,
                "best_clear_hour_local": 9,
                "precipitation_mm": 0,
                "min_visibility_m": 24000,
                "optical_verdict": "clear",
            }
        ],
        "best_optical_day": "2026-07-15",
        "note": "Cloud cover gates OPTICAL (Sentinel-2, daylight only).",
        "attribution": "Weather data by Open-Meteo.com (https://open-meteo.com/), CC BY 4.0.",
    },
}


@respx.mock
def test_weather_observability_parses_and_encodes(client):
    route = respx.get(f"{BASE_URL}/api/v1/weather").mock(
        return_value=httpx.Response(200, json=_WEATHER_JSON)
    )

    result = client.weather.observability(lat=48.85, lon=2.35, end_date="2026-07-22")

    assert len(result) == 1
    day = result.weather.days[0]
    assert day.date == "2026-07-15"
    assert day.overpass_cloud_cover_pct == 18
    assert day.optical_verdict == "clear"
    assert result.weather.best_optical_day == "2026-07-15"
    # Mandatory CC BY 4.0 credit is preserved for the caller to surface.
    assert result.weather.attribution is not None and "Open-Meteo" in result.weather.attribution
    assert result.meta.source == "forecast"
    assert result.meta.tokens is not None and result.meta.tokens.charged == 1

    params = dict(httpx.QueryParams(route.calls.last.request.url.query))
    assert params["lat"] == "48.85"
    assert params["lon"] == "2.35"
    assert params["end_date"] == "2026-07-22"
    assert route.calls.last.request.headers["authorization"] == f"Bearer {API_KEY}"
