import httpx
import respx
from conftest import BASE_URL


def _page(ids, cursor, has_more):
    return {
        "meta": {"count": len(ids), "next_cursor": cursor, "has_more": has_more},
        "signals": [{"id": i} for i in ids],
    }


@respx.mock
def test_iterate_follows_cursor(client):
    responses = [
        httpx.Response(200, json=_page(["e1", "e2"], "cur2", True)),
        httpx.Response(200, json=_page(["e3", "e4"], None, False)),
    ]
    route = respx.get(f"{BASE_URL}/api/v1/signals").mock(side_effect=responses)

    collected = [s.id for s in client.signals.iterate(bbox=[0, 0, 1, 1])]

    assert collected == ["e1", "e2", "e3", "e4"]
    assert route.call_count == 2
    # Second call carries the cursor from the first page.
    second = route.calls[1].request
    assert dict(httpx.QueryParams(second.url.query))["cursor"] == "cur2"


@respx.mock
def test_iterate_stops_without_cursor(client):
    respx.get(f"{BASE_URL}/api/v1/signals").mock(
        return_value=httpx.Response(200, json=_page(["e1"], None, True))
    )
    # has_more is True but next_cursor is None -> must not loop forever.
    collected = [s.id for s in client.signals.iterate()]
    assert collected == ["e1"]
