"""The 3-day pass over the SDK: one endpoint, one pass (5.0.0).

What these assertions protect:

* ``buy()`` sends no body — ``offer`` was removed on 2026-10-21 and the server refuses it;
* the purchase reads back ``covers``, ``charged`` and ``free`` (the account's one free pass);
* ``get()`` exposes what one pass opens on the caller's plan and whether the free one is unused.
"""

import httpx
import respx
from conftest import BASE_URL

PATH = f"{BASE_URL}/api/v1/satellite-pass"
KINDS = ["event_detail", "viirs", "nisar"]


def _bought(**over):
    body = {
        "ok": True,
        "pass": {
            "id": "p1",
            "covers": KINDS,
            "starts_at": "2026-10-21T00:00:00Z",
            "expires_at": "2026-10-24T00:00:00Z",
        },
        "charged": 300,
        "free": False,
        "tokens_remaining": 1700,
    }
    return {**body, **over}


@respx.mock
def test_buy_sends_no_body(client):
    route = respx.post(PATH).mock(return_value=httpx.Response(201, json=_bought()))
    result = client.satellite_pass.buy()
    assert route.calls[0].request.content == b""
    assert result.pass_.covers == KINDS
    assert result.charged == 300
    assert result.free is False


@respx.mock
def test_the_first_pass_reads_back_as_free(client):
    respx.post(PATH).mock(
        return_value=httpx.Response(201, json=_bought(charged=0, free=True, tokens_remaining=200))
    )
    result = client.satellite_pass.buy()
    assert result.free is True
    assert result.charged == 0


@respx.mock
def test_get_says_what_one_pass_opens(client):
    respx.get(PATH).mock(
        return_value=httpx.Response(
            200,
            json={
                "name": "3-day pass",
                "active": None,
                "offer": {"tokens": 300, "hours": 72, "covers": KINDS},
                "opens": ["signals.full_detail", "signals.live"],
                "plan_includes_sensors": [],
                "plan_includes": False,
                "first_pass_free": True,
                "charged": 0,
            },
        )
    )
    state = client.satellite_pass.get()
    assert state.name == "3-day pass"
    assert state.offer is not None and state.offer.hours == 72
    assert state.opens == ["signals.full_detail", "signals.live"]
    assert state.plan_includes is False
    assert state.first_pass_free is True
