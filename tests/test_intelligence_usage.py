import httpx
import respx
from conftest import BASE_URL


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
                "content": "assessment text",
                "meta": {"tokens": {"charged": 5, "remaining": 955}},
            },
        )
    )
    result = client.intelligence.assess(123, kind="quick")
    assert result.content == "assessment text"
    assert result.tokens is not None and result.tokens.charged == 5
    import json

    body = json.loads(route.calls.last.request.content)
    assert body == {"eventId": 123, "kind": "quick"}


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
