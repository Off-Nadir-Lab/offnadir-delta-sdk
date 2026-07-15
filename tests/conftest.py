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
            "min_severity": 5.0,
            "escalating": True,
            "sort": "severity",
            "count": 2,
            "next_cursor": None,
            "has_more": False,
            "tokens": {"charged": 3, "remaining": 997},
        },
        "signals": [
            {
                "id": 111,
                "event_date": "2026-07-11",
                "category": "conflict",
                "title": "Strike reported",
                "lat": 50.4,
                "lng": 30.5,
                # severity/goldstein come back as ints; models widen to float.
                "severity_score": 7,
                "goldstein_scale": -8,
                "cross_border_risk": True,
                # AI-enrichment fields are strings / lists in production, not bool/number.
                "confidence": "high",
                "infrastructure_target": "civilian infrastructure",
                "market_impact": ["defense"],
                "actors": {"actor1": "A", "actor2": "B"},
                "collection": {"rs_level": "GSD<1m", "rs_niirs": "NIIRS 5"},
            },
            {"id": 112, "title": "Second event", "severity_score": 6.1},
        ],
    }
