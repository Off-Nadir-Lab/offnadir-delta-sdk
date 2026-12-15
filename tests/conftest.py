import pytest

from offnadir_delta import AsyncClient, Client

BASE_URL = "https://api.test"
API_KEY = "ond_" + "0" * 48


@pytest.fixture()
def client():
    c = Client(api_key=API_KEY, base_url=BASE_URL, max_retries=2)
    yield c
    c.close()


@pytest.fixture()
async def aclient():
    c = AsyncClient(api_key=API_KEY, base_url=BASE_URL, max_retries=2)
    yield c
    await c.close()


@pytest.fixture()
def signals_page():
    return {
        "meta": {
            "start_date": "2026-07-05",
            "end_date": "2026-07-12",
            "bbox": [22.0, 44.0, 40.0, 53.0],
            "categories": None,
            "markets": None,
            "min_geoint_level": 4,
            "sort": "geoint",
            "count": 2,
            "next_cursor": None,
            "has_more": False,
            "tokens": {"charged": 3, "remaining": 997},
        },
        "signals": [
            {
                "id": "8f2a1c44-9b3e-4d1a-8f6c-2f0b7d9e5a31",
                "occurred_at": "2026-07-11T04:10:00Z",
                "category": "conflict",
                "title": "Strike reported",
                "lat": 50.4,
                "lng": 30.5,
                # severity comes back as an int; the model widens it to float.
                "severity_score": 7,
                "cross_border_risk": True,
                # AI-enrichment fields are strings / lists in production, not bool/number.
                "confidence": "high",
                "infrastructure_target": "civilian infrastructure",
                "market_impact": ["defense"],
                "actors": ["A", "B"],
                "collection": {"rs_level": "GSD<1m", "rs_niirs": "NIIRS 5"},
            },
            {
                "id": "2c9d5e10-7b6a-4f3e-9a1d-5e8c0b2f4a67",
                "title": "Second event",
                "severity_score": 6.1,
            },
        ],
    }
