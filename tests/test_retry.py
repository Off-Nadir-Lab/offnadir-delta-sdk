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


@respx.mock
def test_short_retry_after_429_is_retried(client, monkeypatch, signals_page):
    slept = []
    monkeypatch.setattr("offnadir_delta.client.time.sleep", lambda s: slept.append(s))
    route = respx.get(f"{BASE_URL}/api/v1/signals").mock(
        side_effect=[
            httpx.Response(429, json={"error": "Rate limit exceeded", "code": "RATE_LIMIT_EXCEEDED"}, headers={"Retry-After": "12"}),
            httpx.Response(200, json=signals_page),
        ]
    )
    client.signals.list()
    assert route.call_count == 2
    assert slept == [12.0]


@respx.mock
def test_daily_allowance_429_raises_with_denial_instead_of_sleeping(client, monkeypatch):
    from offnadir_delta.errors import RateLimitError

    monkeypatch.setattr("offnadir_delta.client.time.sleep", lambda _s: (_ for _ in ()).throw(AssertionError("slept")))
    denial = {"code": "plan_limit", "decision": "api.requests_per_day", "limit": 100, "required_plan": {"id": "starter", "name": "Starter"}, "message": "Your plan allows 100 api calls per day."}
    route = respx.get(f"{BASE_URL}/api/v1/signals").mock(
        return_value=httpx.Response(429, json={"error": "Rate limit exceeded", "code": "RATE_LIMIT_EXCEEDED", "denial": denial}, headers={"Retry-After": "40000"})
    )
    try:
        client.signals.list()
        raise AssertionError("expected RateLimitError")
    except RateLimitError as e:
        assert e.retry_after == 40000.0
        assert e.denial and e.denial["decision"] == "api.requests_per_day"
    assert route.call_count == 1
