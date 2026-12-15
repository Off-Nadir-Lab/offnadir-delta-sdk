import inspect

import httpx
import pytest
import respx
from conftest import API_KEY, BASE_URL

from offnadir_delta.models import SignalsMeta

SIGNAL_A = "8f2a1c44-9b3e-4d1a-8f6c-2f0b7d9e5a31"
SIGNAL_B = "2c9d5e10-7b6a-4f3e-9a1d-5e8c0b2f4a67"


@respx.mock
def test_signals_list_parses_and_encodes(client, signals_page):
    route = respx.get(f"{BASE_URL}/api/v1/signals").mock(
        return_value=httpx.Response(200, json=signals_page)
    )

    page = client.signals.list(
        bbox=[22, 44, 40, 53],
        start_date="2026-09-21",
        end_date="2026-09-27",
        categories=["conflict", "unrest"],
        stages=["pinpointed", "localized"],
        sort="geoint",
        limit=100,
    )

    assert len(page) == 2
    first = page.signals[0]
    assert first.id == SIGNAL_A  # a UUID string, never an integer
    assert first.severity_score == 7.0  # int in payload, widened to float
    assert first.cross_border_risk is True
    # AI-enrichment fields keep their production shapes (str / list), not bool/number.
    assert first.confidence == "high"
    assert first.infrastructure_target == "civilian infrastructure"
    assert first.market_impact == ["defense"]
    assert first.actors == ["A", "B"]
    assert first.collection is not None and first.collection.rs_niirs == "NIIRS 5"
    assert page.meta.tokens is not None and page.meta.tokens.charged == 3

    request = route.calls.last.request
    params = dict(httpx.QueryParams(request.url.query))
    assert params["bbox"] == "22.0,44.0,40.0,53.0"
    assert params["categories"] == "conflict,unrest"
    assert params["start_date"] == "2026-09-21"
    assert params["end_date"] == "2026-09-27"
    assert params["stages"] == "pinpointed,localized"
    assert params["sort"] == "geoint"
    # Auth is sent both ways.
    assert request.headers["authorization"] == f"Bearer {API_KEY}"
    assert request.headers["x-api-key"] == API_KEY


@respx.mock
def test_signals_list_sends_the_watchfloor_filters(client, signals_page):
    """The filters the app applies server-side reach the API under their REST names."""
    route = respx.get(f"{BASE_URL}/api/v1/signals").mock(
        return_value=httpx.Response(200, json=signals_page)
    )
    client.signals.list(
        q='drone -"red sea"',
        recency="1h",
        stages=["localized", "pinpointed"],
        min_publishers=3,
        placement="list",
        min_geoint_level=4,
        markets=["energy"],
    )
    params = dict(httpx.QueryParams(route.calls.last.request.url.query))
    assert params == {
        "q": 'drone -"red sea"',
        "recency": "1h",
        "stages": "localized,pinpointed",
        "min_publishers": "3",
        "placement": "list",
        "min_geoint_level": "4",
        "markets": "energy",
    }


@respx.mock
def test_signals_list_sends_linked_to(client, signals_page):
    """The Watchfloor's "Filter to these events" on a connector reaches the API as linked_to."""
    route = respx.get(f"{BASE_URL}/api/v1/signals").mock(
        return_value=httpx.Response(200, json=signals_page)
    )
    client.signals.list(linked_to="actor:donald trump")
    params = dict(httpx.QueryParams(route.calls.last.request.url.query))
    assert params == {"linked_to": "actor:donald trump"}


@pytest.mark.parametrize("method", ["list", "iterate"])
def test_signals_take_linked_to_everywhere(client, aclient, method):
    for resource in (client.signals, aclient.signals):
        assert "linked_to" in inspect.signature(getattr(resource, method)).parameters



@respx.mock
def test_signals_list_sends_watch_id(client, signals_page):
    """The Watchfloor's "Near my places" for one place reaches the API as watch_id."""
    route = respx.get(f"{BASE_URL}/api/v1/signals").mock(
        return_value=httpx.Response(200, json=signals_page)
    )
    client.signals.list(watch_id="0b6f2d3e-6c3a-4a47-9b1e-2f7c1a9d8e55")
    params = dict(httpx.QueryParams(route.calls.last.request.url.query))
    assert params == {"watch_id": "0b6f2d3e-6c3a-4a47-9b1e-2f7c1a9d8e55"}


@pytest.mark.parametrize("method", ["list", "iterate"])
def test_signals_take_watch_id_everywhere(client, aclient, method):
    for resource in (client.signals, aclient.signals):
        assert "watch_id" in inspect.signature(getattr(resource, method)).parameters

RETIRED_SIGNAL_PARAMS = (
    "date",
    "days",
    "reported_since",
    "plottable_only",
    "unplottable_only",
    "observable_only",
    "escalating",
    "min_severity",
    "min_geoint",
    "created_since",
    "response_format",
    # 2.0.0: the Map's own filters left the app (it uses the Watchfloor's), so they left the API.
    "observable",
    "sensors",
    "collection_levels",
    "escalation_trends",
)


@pytest.mark.parametrize("method", ["list", "iterate"])
@pytest.mark.parametrize("name", RETIRED_SIGNAL_PARAMS)
def test_signals_do_not_take_retired_params(client, aclient, method, name):
    """The server refuses these (400): the app offers no such choice. The SDK does not send them."""
    for resource in (client.signals, aclient.signals):
        assert name not in inspect.signature(getattr(resource, method)).parameters


def test_signals_meta_echoes_the_screen_filters():
    meta = SignalsMeta.model_validate(
        {
            "recency": "24h",
            "min_geoint_level": 4,
            "min_publishers": 3,
            "placement": "map",
            "updated_since": "2026-09-25T06:00:00Z",
            "filter_clamp": {"dropped": ["q"]},
            "dropped_by_stage_count": 1,
            "dropped_by_text_count": 2,
            "dropped_by_placement_count": 3,
            "dropped_by_recency_count": 4,
        }
    )
    assert meta.recency == "24h"
    assert meta.min_geoint_level == 4
    assert meta.min_publishers == 3
    assert meta.placement == "map"
    assert meta.updated_since == "2026-09-25T06:00:00Z"
    assert meta.filter_clamp == {"dropped": ["q"]}
    assert (
        meta.dropped_by_stage_count,
        meta.dropped_by_text_count,
        meta.dropped_by_placement_count,
        meta.dropped_by_recency_count,
    ) == (1, 2, 3, 4)
    for gone in (
        "min_severity", "escalating", "min_geoint", "plottable_only", "since_mode",
        "observable", "sensors", "collection_levels", "escalation_trends",
        "dropped_by_observable_count", "dropped_by_sensor_count",
        "dropped_by_collection_level_count", "dropped_by_escalation_trend_count",
    ):
        assert gone not in SignalsMeta.model_fields


@respx.mock
def test_signals_iter_and_len(client, signals_page):
    respx.get(f"{BASE_URL}/api/v1/signals").mock(
        return_value=httpx.Response(200, json=signals_page)
    )
    page = client.signals.list()
    assert [s.id for s in page] == [SIGNAL_A, SIGNAL_B]


@respx.mock
def test_rate_limit_captured(client, signals_page):
    respx.get(f"{BASE_URL}/api/v1/signals").mock(
        return_value=httpx.Response(
            200,
            json=signals_page,
            headers={
                "X-RateLimit-Limit": "10000",
                "X-RateLimit-Remaining": "9999",
                "X-RateLimit-Reset": "1752000000",
            },
        )
    )
    client.signals.list()
    assert client.last_rate_limit is not None
    assert client.last_rate_limit.limit == 10000
    assert client.last_rate_limit.remaining == 9999


def test_signal_types_the_as_of_withheld_fields():
    # as_of の一覧の行（OFF-1215）：伏せた欄と今の値のまま残した欄の名前を型つきで読む
    from offnadir_delta.models import Signal

    s = Signal.model_validate(
        {
            "id": "x",
            "as_of_point": "ledger",
            "last_reported_at": None,
            "development_count": None,
            "as_of_withheld": ["last_reported_at", "development_count"],
            "as_of_today_values": ["reporting.distinct_hosts"],
        }
    )
    assert s.as_of_withheld == ["last_reported_at", "development_count"]
    assert s.as_of_today_values == ["reporting.distinct_hosts"]
    assert s.development_count is None
    assert "as_of_withheld" not in (s.model_extra or {})


def test_collection_observability_by_purpose_is_typed():
    """OFF-1480: the per-purpose answers parse into PurposeObservability; withheld is None."""
    from offnadir_delta.models import Collection, PurposeObservability

    c = Collection.model_validate(
        {
            "observable": True,
            "observable_reason": "visible_at_observability_3",
            "observable_purpose": "occurrence",
            "observability_by_purpose": {
                "occurrence": {"status": "observable", "reason": "visible_at_observability_3", "timing_constraint": None},
                "extent": {"status": "limited", "reason": "peak_passes_within_hours", "timing_constraint": "within_hours_of_peak"},
            },
        }
    )
    assert c.observable_purpose == "occurrence"
    assert isinstance(c.observability_by_purpose["extent"], PurposeObservability)
    assert c.observability_by_purpose["extent"].timing_constraint == "within_hours_of_peak"
    assert Collection.model_validate({"observability_by_purpose": None}).observability_by_purpose is None
