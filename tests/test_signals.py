import httpx
import respx
from conftest import API_KEY, BASE_URL


@respx.mock
def test_signals_list_parses_and_encodes(client, signals_page):
    route = respx.get(f"{BASE_URL}/api/v1/signals").mock(
        return_value=httpx.Response(200, json=signals_page)
    )

    page = client.signals.list(
        bbox=[22, 44, 40, 53],
        days=7,
        categories=["conflict", "unrest"],
        min_severity=5,
        escalating=True,
        sort="severity",
        limit=100,
    )

    assert len(page) == 2
    first = page.signals[0]
    assert first.id == 111
    assert first.severity_score == 7.0  # int in payload, widened to float
    assert first.cross_border_risk is True
    # AI-enrichment fields keep their production shapes (str / list), not bool/number.
    assert first.confidence == "high"
    assert first.infrastructure_target == "civilian infrastructure"
    assert first.market_impact == ["defense"]
    assert first.actors is not None and first.actors.actor1 == "A"
    assert first.collection is not None and first.collection.rs_niirs == "NIIRS 5"
    assert page.meta.tokens is not None and page.meta.tokens.charged == 3

    request = route.calls.last.request
    params = dict(httpx.QueryParams(request.url.query))
    assert params["bbox"] == "22.0,44.0,40.0,53.0"
    assert params["categories"] == "conflict,unrest"
    assert params["escalating"] == "true"
    assert params["sort"] == "severity"
    # Auth is sent both ways.
    assert request.headers["authorization"] == f"Bearer {API_KEY}"
    assert request.headers["x-api-key"] == API_KEY


@respx.mock
def test_signals_iter_and_len(client, signals_page):
    respx.get(f"{BASE_URL}/api/v1/signals").mock(
        return_value=httpx.Response(200, json=signals_page)
    )
    page = client.signals.list()
    assert [s.id for s in page] == [111, 112]


@respx.mock
def test_rate_limit_captured(client, signals_page):
    respx.get(f"{BASE_URL}/api/v1/signals").mock(
        return_value=httpx.Response(
            200,
            json=signals_page,
            headers={
                "X-RateLimit-Limit": "10000",
                "X-RateLimit-Remaining": "9999",
                "X-RateLimit-Reset": "1752000000",
            },
        )
    )
    client.signals.list()
    assert client.last_rate_limit is not None
    assert client.last_rate_limit.limit == 10000
    assert client.last_rate_limit.remaining == 9999


@respx.mock
def test_stats_and_hotspots(client):
    respx.get(f"{BASE_URL}/api/v1/signals/stats").mock(
        return_value=httpx.Response(
            200,
            json={
                "meta": {"total": 5, "tokens": {"charged": 1, "remaining": 999}},
                "stats": {
                    "by_category": [{"category": "conflict", "count": 3}],
                    "by_day": [{"date": "2026-07-11", "count": 5}],
                },
            },
        )
    )
    stats = client.signals.stats(bbox=[22, 44, 40, 53], days=7)
    assert stats.meta.total == 5
    assert stats.stats.by_category[0].count == 3

    respx.get(f"{BASE_URL}/api/v1/signals/hotspots").mock(
        return_value=httpx.Response(
            200,
            json={
                "meta": {"precision": 0.5, "point_count": 1, "tokens": {"charged": 1}},
                "hotspots": [
                    {"lat": 50.0, "lng": 30.0, "count": 4, "max_severity": 8.0,
                     "categories": ["conflict"]}
                ],
            },
        )
    )
    hs = client.signals.hotspots(bbox=[22, 44, 40, 53], precision=0.5)
    assert len(hs) == 1
    assert hs.hotspots[0].count == 4
    assert hs.meta.precision == 0.5
