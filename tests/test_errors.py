import httpx
import pytest
import respx
from conftest import BASE_URL

from offnadir_delta.errors import (
    AuthenticationError,
    InsufficientTokensError,
    InvalidRequestError,
    PermissionDeniedError,
    RateLimitError,
)


@respx.mock
def test_401_maps_to_authentication_error(client):
    respx.get(f"{BASE_URL}/api/v1/signals").mock(
        return_value=httpx.Response(
            401, json={"error": "Invalid API key", "code": "unauthorized",
                       "requestId": "req_abc"}
        )
    )
    with pytest.raises(AuthenticationError) as exc:
        client.signals.list()
    assert exc.value.status_code == 401
    assert exc.value.code == "unauthorized"
    assert exc.value.request_id == "req_abc"


@respx.mock
def test_403_plan_gate(client):
    respx.post(f"{BASE_URL}/api/v1/analyst").mock(
        return_value=httpx.Response(403, json={"error": "Pro plan required",
                                               "code": "forbidden"})
    )
    with pytest.raises(PermissionDeniedError):
        client.intelligence.analyst("what is happening?")


@respx.mock
def test_402_insufficient_tokens_details(client):
    respx.get(f"{BASE_URL}/api/v1/signals").mock(
        return_value=httpx.Response(
            402,
            json={
                "error": "Insufficient tokens",
                "code": "insufficient_tokens",
                "details": {"required": 3, "available": 1, "shortage": 2},
            },
        )
    )
    with pytest.raises(InsufficientTokensError) as exc:
        client.signals.list()
    assert exc.value.required == 3
    assert exc.value.available == 1
    assert exc.value.shortage == 2


@respx.mock
def test_400_invalid_input(client):
    respx.get(f"{BASE_URL}/api/v1/imagery").mock(
        return_value=httpx.Response(400, json={"error": "bbox required",
                                               "code": "invalid_input"})
    )
    with pytest.raises(InvalidRequestError):
        client.imagery.search(bbox=[0, 0, 1, 1])


@respx.mock
def test_429_retry_after(client, monkeypatch):
    # Disable real sleeping so the retry path is fast.
    monkeypatch.setattr("offnadir_delta.client.time.sleep", lambda _s: None)
    respx.get(f"{BASE_URL}/api/v1/signals").mock(
        return_value=httpx.Response(
            429,
            json={"error": "slow down", "code": "rate_limit_exceeded"},
            headers={"Retry-After": "2"},
        )
    )
    with pytest.raises(RateLimitError) as exc:
        client.signals.list()
    assert exc.value.retry_after == 2.0


def test_bbox_validation(client):
    with pytest.raises(ValueError):
        client.signals.list(bbox=[1, 2, 3])
