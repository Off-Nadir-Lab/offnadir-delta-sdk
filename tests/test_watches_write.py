"""Creating and closing a watch over the SDK sends what the server accepts.

* an event watch is keyed by the signal's id, a UUID string — the old numeric id is not accepted;
* closing requires ``close_reason``, so the SDK has to be able to send it;
* optional fields are omitted rather than sent as null.
"""

import json

import httpx
import respx
from conftest import BASE_URL

WATCH = "3f1b2a00-0000-4000-8000-000000000000"
EVENT = "9d2e7c10-0000-4000-8000-000000000000"


@respx.mock
def test_event_watch_sends_the_uuid(client):
    route = respx.post(f"{BASE_URL}/api/v1/watches").mock(
        return_value=httpx.Response(201, json={"watch": {"id": WATCH}, "already_existed": False})
    )
    client.watches.create("event", event_id=EVENT)
    assert json.loads(route.calls[0].request.read()) == {"target_type": "event", "event_id": EVENT}


@respx.mock
def test_close_sends_the_reason(client):
    route = respx.patch(f"{BASE_URL}/api/v1/watches/{WATCH}").mock(
        return_value=httpx.Response(200, json={"watch": {"id": WATCH, "status": "closed"}})
    )
    client.watches.update(WATCH, status="closed", close_reason="resolved")
    sent = json.loads(route.calls[0].request.read())
    assert sent == {"status": "closed", "close_reason": "resolved"}


@respx.mock
def test_create_many_sends_the_list_and_sites(client):
    route = respx.post(f"{BASE_URL}/api/v1/watches/bulk").mock(
        return_value=httpx.Response(
            201,
            json={
                "list": {"id": "b07c", "name": "Red Sea ports"},
                "rows": [{"index": 0, "status": "created", "watch_id": WATCH, "reason": None},
                         {"index": 1, "status": "over_limit", "watch_id": None, "reason": None}],
                "counts": {"created": 1, "over_limit": 1},
                "limits": {"max_active": 3, "used_active": 3, "remaining": 0},
                "denial": {"plan": "starter"},
            },
        )
    )
    sites = [
        {"name": "Port Sudan", "lat": 19.61, "lon": 37.22},
        {"name": "Jeddah", "lat": 21.46, "lon": 39.17, "scale": "city"},
    ]
    res = client.watches.create_many(sites, list_name="Red Sea ports")
    sent = json.loads(route.calls[0].request.read())
    assert sent == {"list_name": "Red Sea ports", "sites": sites}
    assert [r.status for r in res.rows] == ["created", "over_limit"]
    assert res.list == {"id": "b07c", "name": "Red Sea ports"}


@respx.mock
def test_lists_reads_the_watch_lists(client):
    respx.get(f"{BASE_URL}/api/v1/watch-lists").mock(
        return_value=httpx.Response(
            200, json={"lists": [{"id": "b07c", "name": "Red Sea ports", "site_count": 2}]}
        )
    )
    lists = client.watches.lists()
    assert [(x.name, x.site_count) for x in lists] == [("Red Sea ports", 2)]


@respx.mock
def test_create_many_without_a_list_sends_only_the_sites(client):
    route = respx.post(f"{BASE_URL}/api/v1/watches/bulk").mock(
        return_value=httpx.Response(201, json={"list": None, "rows": [], "counts": {}})
    )
    res = client.watches.create_many([{"name": "Port Sudan", "lat": 19.61, "lon": 37.22}])
    assert json.loads(route.calls[0].request.read()) == {
        "sites": [{"name": "Port Sudan", "lat": 19.61, "lon": 37.22}]
    }
    assert res.list is None


@respx.mock
def test_set_list_sends_null_to_take_watches_out(client):
    route = respx.post(f"{BASE_URL}/api/v1/watches/list-membership").mock(
        return_value=httpx.Response(200, json={"list": None, "rows": []})
    )
    client.watches.set_list([WATCH], None)
    assert json.loads(route.calls[0].request.read()) == {"watch_ids": [WATCH], "list_id": None}


@respx.mock
def test_rename_and_delete_a_list(client):
    patch = respx.patch(f"{BASE_URL}/api/v1/watch-lists/b07c").mock(
        return_value=httpx.Response(200, json={"list": {"id": "b07c", "name": "Gulf ports"}})
    )
    delete = respx.delete(f"{BASE_URL}/api/v1/watch-lists/b07c").mock(
        return_value=httpx.Response(200, json={"deleted": True, "released": 3})
    )
    client.watches.update_list("b07c", name="Gulf ports")
    assert json.loads(patch.calls[0].request.read()) == {"name": "Gulf ports"}
    assert client.watches.delete_list("b07c")["released"] == 3
    assert delete.called


@respx.mock
def test_route_watch_sends_the_line_band_and_triggers(client):
    route = respx.post(f"{BASE_URL}/api/v1/watches").mock(
        return_value=httpx.Response(201, json={"watch": {"id": WATCH}, "already_existed": False})
    )
    line = [[56.0, 26.0], [56.6, 26.6], [57.2, 25.6]]
    client.watches.create(
        "route",
        route=line,
        band_km=40,
        triggers={"attack_within_km": 15, "mine_claims": True, "surge": None},
    )
    assert json.loads(route.calls[0].request.read()) == {
        "target_type": "route",
        "route": line,
        "band_km": 40,
        "triggers": {"attack_within_km": 15, "mine_claims": True, "surge": None},
    }
