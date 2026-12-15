"""What a named place, facility or actor is (``entities.reference``, added 2026-09-26).

What these assertions protect:

* the call reaches ``GET /api/v1/reference`` with ``name`` and, only when given, ``entity_id``;
* ``basis`` survives the model — it is what separates an absent article (``not_found``) from a
  source that could not be reached (``unavailable``) and from a plan that withholds it
  (``plan_locked``), and a caller that loses it cannot tell the three apart.
"""

import httpx
import respx
from conftest import BASE_URL

_ATTRIBUTION = "Text: Wikipedia contributors, CC BY-SA 4.0. Images: licence per file, as stated."

_FOUND = {
    "query": {"name": "Ras Tanura"},
    "basis": "stored",
    "profile": {
        "title": "Ras Tanura",
        "page_url": "https://en.wikipedia.org/wiki/Ras_Tanura",
        "image": {"url": "https://upload.wikimedia.org/x.jpg", "license": "Public domain"},
        "facts": [{"label": "Type", "value": "Governorate"}],
    },
    "plan_lock": None,
    "attribution": _ATTRIBUTION,
}


@respx.mock
def test_reference_sends_the_name_and_keeps_the_basis(client):
    route = respx.get(f"{BASE_URL}/api/v1/reference").mock(
        return_value=httpx.Response(200, json=_FOUND)
    )
    res = client.entities.reference("Ras Tanura")
    assert route.called
    assert dict(route.calls.last.request.url.params) == {"name": "Ras Tanura"}
    assert res.basis == "stored"
    assert res.profile is not None and res.profile["title"] == "Ras Tanura"
    assert res.attribution and "CC BY-SA" in res.attribution


@respx.mock
def test_reference_passes_the_facility_id_and_reads_a_plan_lock(client):
    locked = {
        "query": {"name": "Ras Tanura"},
        "basis": "plan_locked",
        "profile": None,
        "plan_lock": {"required_plan": "starter", "anonymous": False},
        "attribution": _ATTRIBUTION,
    }
    route = respx.get(f"{BASE_URL}/api/v1/reference").mock(
        return_value=httpx.Response(200, json=locked)
    )
    res = client.entities.reference("Ras Tanura", entity_id="3f1b2a00-0000-4000-8000-000000000000")
    assert (
        route.calls.last.request.url.params["entity_id"] == "3f1b2a00-0000-4000-8000-000000000000"
    )
    assert res.basis == "plan_locked"
    assert res.plan_lock == {"required_plan": "starter", "anonymous": False}
    assert res.profile is None


@respx.mock
async def test_async_reference(aclient):
    respx.get(f"{BASE_URL}/api/v1/reference").mock(return_value=httpx.Response(200, json=_FOUND))
    res = await aclient.entities.reference("Ras Tanura")
    assert res.basis == "stored"
