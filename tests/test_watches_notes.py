"""Notes over the SDK: a watch can be written on, and writing is cheap.

The API, MCP and the app gained notes in one release; the SDK is checked here because it is the
surface nobody exercises by accident — a wrong path or a dropped field is only found by a user
otherwise (which is why `sdkSurfaceParity.test.ts` exists on the TS side).

What these assertions protect:

* the **path**: notes hang off `/api/v1/watches/{id}/notes`;
* **a note needs nothing but its text** — if `confidence` ever becomes required again, writing
  gets expensive and the ledger goes empty, which is the failure this surface was rebuilt to fix;
* optional fields are omitted rather than sent as null;
* a `title` makes it a thread and a `parent_id` makes it a reply — both optional.
"""

import json

import httpx
import respx
from conftest import BASE_URL

WATCH = "3f1b2a00-0000-4000-8000-000000000000"


@respx.mock
def test_a_note_needs_only_its_text(client):
    route = respx.post(f"{BASE_URL}/api/v1/watches/{WATCH}/notes").mock(
        return_value=httpx.Response(
            200, json={"note": {"id": "b1c2", "note": "Port notice differs.", "confidence": None}}
        )
    )
    res = client.watches.add_note(WATCH, note="Port notice differs.")
    assert route.called
    assert json.loads(route.calls[0].request.read()) == {"note": "Port notice differs."}
    assert res.note is not None
    assert res.note["confidence"] is None


@respx.mock
def test_confidence_turns_it_into_a_judgment(client):
    route = respx.post(f"{BASE_URL}/api/v1/watches/{WATCH}/notes").mock(
        return_value=httpx.Response(
            200,
            json={
                "note": {
                    "id": "b1c2",
                    "note": "Loading has stopped.",
                    "confidence": "moderate",
                    "likelihood": "likely",
                    "supersedes_id": "a0b1",
                }
            },
        )
    )
    res = client.watches.add_note(
        WATCH,
        note="Loading has stopped.",
        confidence="moderate",
        likelihood="likely",
        gaps=["no post-event SAR"],
    )
    body = json.loads(route.calls[0].request.read())
    assert body["confidence"] == "moderate"
    assert body["likelihood"] == "likely"
    assert body["gaps"] == ["no post-event SAR"]
    # A judgment supersedes the previous judgment instead of erasing it.
    assert res.note is not None
    assert res.note["supersedes_id"] == "a0b1"


@respx.mock
def test_omits_what_was_not_stated(client):
    respx.post(f"{BASE_URL}/api/v1/watches/{WATCH}/notes").mock(
        return_value=httpx.Response(200, json={"note": {"id": "b1c2", "note": "x"}})
    )
    client.watches.add_note(WATCH, note="x")
    body = respx.calls[0].request.read()
    # Omitted, not null: the caller declined to state these, rather than stating "none".
    assert b"confidence" not in body
    assert b"likelihood" not in body


@respx.mock
def test_a_title_starts_a_thread_and_a_parent_id_replies(client):
    route = respx.post(f"{BASE_URL}/api/v1/watches/{WATCH}/notes").mock(
        return_value=httpx.Response(
            200, json={"note": {"id": "p1", "title": "Whether the toll settles"}}
        )
    )
    client.watches.add_note(WATCH, note="Two outlets disagree.", title="Whether the toll settles")
    assert json.loads(route.calls[0].request.read()) == {
        "note": "Two outlets disagree.",
        "title": "Whether the toll settles",
    }

    client.watches.add_note(WATCH, note="Coast guard now says nine.", parent_id="p1")
    assert json.loads(route.calls[1].request.read()) == {
        "note": "Coast guard now says nine.",
        "parent_id": "p1",
    }


@respx.mock
def test_delete_removes_one_note(client):
    route = respx.delete(f"{BASE_URL}/api/v1/watches/{WATCH}/notes/p1").mock(
        return_value=httpx.Response(200, json={"deleted": "p1"})
    )
    res = client.watches.delete_note(WATCH, "p1")
    assert route.called
    assert res.deleted == "p1"


@respx.mock
def test_notes_come_back_with_the_watch(client):
    respx.get(f"{BASE_URL}/api/v1/watches/{WATCH}").mock(
        return_value=httpx.Response(
            200,
            json={
                "watch": {
                    "id": WATCH,
                    "notes": [
                        {
                            "id": "p1",
                            "note": "Two outlets disagree.",
                            "title": "Whether the toll settles",
                        },
                        {"id": "r1", "note": "Coast guard now says nine.", "parent_id": "p1"},
                    ],
                }
            },
        )
    )
    res = client.watches.get(WATCH)
    assert res.watch is not None
    assert res.watch.notes is not None
    # スレッドの頭と返信は同じ配列で返る（親子は title / parent_id で見分ける）。
    assert res.watch.notes[0]["title"] == "Whether the toll settles"
    assert res.watch.notes[1]["parent_id"] == "p1"
