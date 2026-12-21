"""entities.get(as_of=...) — read a place's history as it stood at a past time (OFF-1668)."""

import httpx
import respx
from conftest import BASE_URL

ENTITY = "f8154845-17be-5234-9300-5ef182fcc18a"
PATH = f"{BASE_URL}/api/v1/entities/{ENTITY}"


@respx.mock
def test_get_sends_as_of_and_types_the_replay(client):
    route = respx.get(PATH).mock(
        return_value=httpx.Response(
            200,
            json={
                "entity": {"id": ENTITY, "canonical": "Port of Odesa"},
                "events": [{"event_id": "e1", "first_reported_at": "2026-12-12T08:00:00Z", "last_reported_at": None,
                            "as_of_withheld": ["last_reported_at"], "as_of_today_values": ["title"]}],
                "event_count": 1,
                "events_24h": 0,
                "as_of": "2026-12-13T13:00:00.000Z",
                "as_of_note": "note",
            },
        )
    )
    out = client.entities.get(ENTITY, as_of="2026-12-13T13:00:00Z")
    assert route.calls.last.request.url.params["as_of"] == "2026-12-13T13:00:00Z"
    assert out.as_of == "2026-12-13T13:00:00.000Z"
    assert out.as_of_note == "note"
    assert out.events[0]["first_reported_at"] == "2026-12-12T08:00:00Z"


@respx.mock
def test_get_without_as_of_sends_no_query(client):
    route = respx.get(PATH).mock(return_value=httpx.Response(200, json={"as_of": None, "as_of_note": None}))
    out = client.entities.get(ENTITY)
    assert "as_of" not in route.calls.last.request.url.params
    assert out.as_of is None


@respx.mock
async def test_async_get_sends_as_of(aclient):
    route = respx.get(PATH).mock(return_value=httpx.Response(200, json={}))
    await aclient.entities.get(ENTITY, as_of="2026-12-13T13:00:00Z")
    assert route.calls.last.request.url.params["as_of"] == "2026-12-13T13:00:00Z"
