import httpx
import respx
from conftest import BASE_URL


@respx.mock
def test_brief_period_is_sent_and_periodic_fields_parse(client):
    route = respx.get(f"{BASE_URL}/api/v1/brief").mock(
        return_value=httpx.Response(
            200,
            json={
                "status": "available",
                "period": {"type": "weekly", "start": "2026-09-21", "end": "2026-09-27"},
                "brief": {"headline": "h"},
                "available_periods": [{"period_start": "2026-09-21", "period_end": "2026-09-27"}],
            },
        )
    )

    result = client.brief.get(period="weekly")

    assert result.status == "available"
    assert result.period == {"type": "weekly", "start": "2026-09-21", "end": "2026-09-27"}
    assert result.available_periods and result.available_periods[0]["period_end"] == "2026-09-27"
    params = dict(httpx.QueryParams(route.calls.last.request.url.query))
    assert params == {"period": "weekly"}


@respx.mock
def test_brief_defaults_to_daily_without_sending_period(client):
    route = respx.get(f"{BASE_URL}/api/v1/brief").mock(
        return_value=httpx.Response(200, json={"status": "available", "brief": {"headline": "d"}})
    )

    client.brief.get(date="2026-09-24")

    params = dict(httpx.QueryParams(route.calls.last.request.url.query))
    assert params == {"date": "2026-09-24"}


def test_signal_target_effects_parse():
    from offnadir_delta.models import Signal

    s = Signal.model_validate(
        {
            "id": "x",
            "target_effects": [
                {"name": "Port", "status": "damaged", "note": None, "disputed": True},
            ],
        }
    )
    assert s.target_effects is not None
    assert s.target_effects[0].status == "damaged" and s.target_effects[0].disputed is True
