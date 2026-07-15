import httpx
import respx
from conftest import BASE_URL


@respx.mock
def test_retries_then_succeeds(client, monkeypatch, signals_page):
    monkeypatch.setattr("offnadir_delta.client.time.sleep", lambda _s: None)
    route = respx.get(f"{BASE_URL}/api/v1/signals").mock(
        side_effect=[
            httpx.Response(503, json={"error": "unavailable"}),
            httpx.Response(200, json=signals_page),
        ]
    )
    page = client.signals.list()
    assert len(page) == 2
    assert route.call_count == 2


@respx.mock
def test_analyst_not_retried(client, monkeypatch):
    monkeypatch.setattr("offnadir_delta.client.time.sleep", lambda _s: None)
    route = respx.post(f"{BASE_URL}/api/v1/analyst").mock(
        side_effect=[
            httpx.Response(503, json={"error": "unavailable"}),
            httpx.Response(200, json={"brief": "should not reach"}),
        ]
    )
    # Non-idempotent: must raise on first failure without retrying.
    try:
        client.intelligence.analyst("q")
    except Exception:
        pass
    assert route.call_count == 1
