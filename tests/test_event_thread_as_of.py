"""developments.thread(as_of=...) — read one event as it stood at a past time (OFF-1114)."""

import httpx
import respx
from conftest import BASE_URL

EVENT = "c9e5af4b-66ef-4964-93db-16d724da6729"
PATH = f"{BASE_URL}/api/v1/events/{EVENT}/thread"


@respx.mock
def test_thread_sends_as_of(client):
    route = respx.get(PATH).mock(return_value=httpx.Response(200, json={"as_of": "2026-11-29T00:00:00.000Z"}))
    out = client.developments.thread(EVENT, as_of="2026-11-29T00:00:00Z")
    assert route.called
    assert route.calls.last.request.url.params["as_of"] == "2026-11-29T00:00:00Z"
    assert out["as_of"] == "2026-11-29T00:00:00.000Z"


@respx.mock
def test_thread_without_as_of_sends_no_query(client):
    route = respx.get(PATH).mock(return_value=httpx.Response(200, json={"as_of": None}))
    client.developments.thread(EVENT)
    assert "as_of" not in route.calls.last.request.url.params


@respx.mock
async def test_async_thread_sends_as_of(aclient):
    route = respx.get(PATH).mock(return_value=httpx.Response(200, json={}))
    await aclient.developments.thread(EVENT, as_of="2026-11-29T00:00:00Z")
    assert route.calls.last.request.url.params["as_of"] == "2026-11-29T00:00:00Z"
