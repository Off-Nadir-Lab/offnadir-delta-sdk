import httpx
import respx
from conftest import BASE_URL


@respx.mock
async def test_async_signals(aclient, signals_page):
    respx.get(f"{BASE_URL}/api/v1/signals").mock(
        return_value=httpx.Response(200, json=signals_page)
    )
    page = await aclient.signals.list(bbox=[22, 44, 40, 53], days=7)
    assert len(page) == 2


@respx.mock
async def test_async_iterate(aclient):
    pages = [
        httpx.Response(200, json={"meta": {"next_cursor": "c2", "has_more": True},
                                  "signals": [{"id": 1}]}),
        httpx.Response(200, json={"meta": {"next_cursor": None, "has_more": False},
                                  "signals": [{"id": 2}]}),
    ]
    respx.get(f"{BASE_URL}/api/v1/signals").mock(side_effect=pages)
    ids = [s.id async for s in aclient.signals.iterate()]
    assert ids == [1, 2]
