import httpx
import pytest
import respx
from conftest import BASE_URL

from offnadir_delta import AnalystBrief, AnalystJobPending
from offnadir_delta.errors import APITimeoutError, OffnadirError


@respx.mock
def test_usage_free_preflight(client):
    respx.get(f"{BASE_URL}/api/v1/usage").mock(
        return_value=httpx.Response(
            200,
            json={
                "tokens": {"allocation": 1000, "used": 40, "remaining": 960},
                "plan": {"api_llm_access": True},
            },
        )
    )
    usage = client.usage()  # callable alias
    assert usage.tokens.remaining == 960
    assert usage.plan.api_llm_access is True


@respx.mock
def test_assess(client):
    route = respx.post(f"{BASE_URL}/api/v1/assess").mock(
        return_value=httpx.Response(
            200,
            json={
                "kind": "quick",
                "cached": False,
                "model": "nova",
                "content": {"summary": "assessment text", "observability": "observable"},
                "context": {
                    "event_id": "8f2a1c44-9b3e-4d1a-8f6c-2f0b7d9e5a31",
                    "satellite_observability": "observable",
                    "imagery_handoff": {
                        "tool": "search_imagery",
                        "handoff_mode": "targeted_collection",
                        "parameters": {"bbox": [30.7, 46.4, 30.8, 46.5], "eventDate": "2026-07-24"},
                    },
                },
                "meta": {"tokens": {"charged": 5, "remaining": 955}},
            },
        )
    )
    result = client.intelligence.assess("8f2a1c44-9b3e-4d1a-8f6c-2f0b7d9e5a31", kind="quick")
    assert result.content == {"summary": "assessment text", "observability": "observable"}
    # The hand-off must survive the model: it is what turns an assessment into a scene search.
    assert result.imagery_handoff is not None
    assert result.imagery_handoff["parameters"]["bbox"] == [30.7, 46.4, 30.8, 46.5]
    assert result.tokens is not None and result.tokens.charged == 5
    import json

    body = json.loads(route.calls.last.request.content)
    assert body == {"eventId": "8f2a1c44-9b3e-4d1a-8f6c-2f0b7d9e5a31", "kind": "quick"}


@respx.mock
def test_analyst_body_includes_bbox(client):
    route = respx.post(f"{BASE_URL}/api/v1/analyst").mock(
        return_value=httpx.Response(
            200, json={"brief": "answer", "meta": {"tokens": {"charged": 12}}}
        )
    )
    result = client.intelligence.analyst("what is escalating?", bbox=[0, 0, 1, 1])
    assert result.brief == "answer"
    import json

    body = json.loads(route.calls.last.request.content)
    assert body["question"] == "what is escalating?"
    assert body["bbox"] == [0.0, 0.0, 1.0, 1.0]


@respx.mock
def test_analyst_pending_and_idempotency_key(client):
    route = respx.post(f"{BASE_URL}/api/v1/analyst").mock(
        return_value=httpx.Response(
            202,
            json={
                "status": "processing",
                "job_id": "job_123",
                "poll_url": "/api/v1/analyst/job_123",
                "message": "still going",
            },
        )
    )
    result = client.intelligence.analyst("long question", idempotency_key="idem-1")
    assert isinstance(result, AnalystJobPending)
    assert result.job_id == "job_123"
    assert result.poll_url == "/api/v1/analyst/job_123"
    assert route.calls.last.request.headers["Idempotency-Key"] == "idem-1"


@respx.mock
def test_analyst_omits_idempotency_header_by_default(client):
    route = respx.post(f"{BASE_URL}/api/v1/analyst").mock(
        return_value=httpx.Response(200, json={"brief": "answer"})
    )
    result = client.intelligence.analyst("quick question")
    assert isinstance(result, AnalystBrief)
    assert "Idempotency-Key" not in route.calls.last.request.headers


@respx.mock
def test_get_job_done(client):
    respx.get(f"{BASE_URL}/api/v1/analyst/job_123").mock(
        return_value=httpx.Response(
            200,
            json={
                "job_id": "job_123",
                "status": "done",
                "brief": {"summary": "answer", "findings": []},
                "meta": {"tokens": {"charged": 18}},
                "created_at": "2026-07-17T00:00:00Z",
                "updated_at": "2026-07-17T00:02:00Z",
            },
        )
    )
    job = client.intelligence.get_job("job_123")
    assert job.status == "done"
    assert job.brief == {"summary": "answer", "findings": []}
    assert job.tokens is not None and job.tokens.charged == 18


@respx.mock
def test_analyst_and_wait_polls_to_done(client, monkeypatch):
    monkeypatch.setattr(
        "offnadir_delta.resources.intelligence.time.sleep", lambda _s: None
    )
    respx.post(f"{BASE_URL}/api/v1/analyst").mock(
        return_value=httpx.Response(
            202, json={"status": "processing", "job_id": "job_9"}
        )
    )
    respx.get(f"{BASE_URL}/api/v1/analyst/job_9").mock(
        side_effect=[
            httpx.Response(200, json={"job_id": "job_9", "status": "running"}),
            httpx.Response(
                200,
                json={
                    "job_id": "job_9",
                    "status": "done",
                    "brief": {"summary": "final"},
                    "meta": {"tokens": {"charged": 30}},
                },
            ),
        ]
    )
    answer = client.intelligence.analyst_and_wait("slow question", poll_interval=0.01)
    assert answer.brief == {"summary": "final"}
    assert answer.tokens is not None and answer.tokens.charged == 30


@respx.mock
def test_analyst_and_wait_job_error_raises(client, monkeypatch):
    monkeypatch.setattr(
        "offnadir_delta.resources.intelligence.time.sleep", lambda _s: None
    )
    respx.post(f"{BASE_URL}/api/v1/analyst").mock(
        return_value=httpx.Response(
            202, json={"status": "processing", "job_id": "job_err"}
        )
    )
    respx.get(f"{BASE_URL}/api/v1/analyst/job_err").mock(
        return_value=httpx.Response(
            200, json={"job_id": "job_err", "status": "error", "error": "boom"}
        )
    )
    with pytest.raises(OffnadirError, match="boom"):
        client.intelligence.analyst_and_wait("bad question", poll_interval=0.01)


@respx.mock
def test_analyst_and_wait_timeout(client, monkeypatch):
    monkeypatch.setattr(
        "offnadir_delta.resources.intelligence.time.sleep", lambda _s: None
    )
    respx.post(f"{BASE_URL}/api/v1/analyst").mock(
        return_value=httpx.Response(
            202, json={"status": "processing", "job_id": "job_slow"}
        )
    )
    respx.get(f"{BASE_URL}/api/v1/analyst/job_slow").mock(
        return_value=httpx.Response(
            200, json={"job_id": "job_slow", "status": "running"}
        )
    )
    # Fake clock so the deadline passes without real waiting.
    now = {"t": 0.0}

    def fake_monotonic():
        now["t"] += 1.0
        return now["t"]

    monkeypatch.setattr(
        "offnadir_delta.resources.intelligence.time.monotonic", fake_monotonic
    )
    with pytest.raises(APITimeoutError, match="job_slow"):
        client.intelligence.analyst_and_wait("slow question", timeout=3.0)


@respx.mock
def test_imagery_search(client):
    respx.get(f"{BASE_URL}/api/v1/imagery").mock(
        return_value=httpx.Response(
            200,
            json={
                "meta": {"collection": "sentinel-2-l2a", "count": 1,
                         "tokens": {"charged": 2}},
                "scenes": [
                    {"id": "S2_X", "collection": "sentinel-2-l2a",
                     "datetime": "2026-07-10T10:00:00Z", "cloud_cover": 12.5,
                     "polarizations": None, "preview": "https://example/preview.png"}
                ],
            },
        )
    )
    result = client.imagery.search(bbox=[0, 0, 1, 1], cloud_cover_max=20)
    assert len(result) == 1
    assert result.scenes[0].id == "S2_X"
    assert result.meta.tokens is not None and result.meta.tokens.charged == 2
