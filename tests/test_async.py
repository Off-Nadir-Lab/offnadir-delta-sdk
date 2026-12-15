import httpx
import respx
from conftest import BASE_URL

from offnadir_delta import AnalystJobPending


@respx.mock
async def test_async_signals(aclient, signals_page):
    respx.get(f"{BASE_URL}/api/v1/signals").mock(
        return_value=httpx.Response(200, json=signals_page)
    )
    page = await aclient.signals.list(bbox=[22, 44, 40, 53], recency="24h")
    assert len(page) == 2


@respx.mock
async def test_async_iterate(aclient):
    pages = [
        httpx.Response(200, json={"meta": {"next_cursor": "c2", "has_more": True},
                                  "signals": [{"id": "e1"}]}),
        httpx.Response(200, json={"meta": {"next_cursor": None, "has_more": False},
                                  "signals": [{"id": "e2"}]}),
    ]
    respx.get(f"{BASE_URL}/api/v1/signals").mock(side_effect=pages)
    ids = [s.id async for s in aclient.signals.iterate()]
    assert ids == ["e1", "e2"]


@respx.mock
async def test_async_analyst_and_wait(aclient, monkeypatch):
    async def no_sleep(_s):
        return None

    monkeypatch.setattr("offnadir_delta.resources.intelligence.asyncio.sleep", no_sleep)
    respx.post(f"{BASE_URL}/api/v1/analyst").mock(
        return_value=httpx.Response(
            202, json={"status": "processing", "job_id": "job_a"}
        )
    )
    respx.get(f"{BASE_URL}/api/v1/analyst/job_a").mock(
        side_effect=[
            httpx.Response(200, json={"job_id": "job_a", "status": "running"}),
            httpx.Response(
                200,
                json={
                    "job_id": "job_a",
                    "status": "done",
                    "brief": {"summary": "async final"},
                    "meta": {"tokens": {"charged": 12}},
                },
            ),
        ]
    )
    pending = await aclient.intelligence.analyst("slow question", idempotency_key="k1")
    assert isinstance(pending, AnalystJobPending)
    job = await aclient.intelligence.get_job(pending.job_id)
    assert job.status == "running"
    # A second ask with the same key would also resolve; wait via the helper.
    answer = await aclient.intelligence.analyst_and_wait(
        "slow question", idempotency_key="k1", poll_interval=0.01
    )
    assert answer.brief == {"summary": "async final"}
