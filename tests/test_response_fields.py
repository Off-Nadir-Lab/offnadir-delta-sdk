"""Fields the server returns are typed, not left in ``model_extra`` (OFF-1416)."""

from __future__ import annotations

from offnadir_delta.models import (
    AnalystJob,
    AnalystJobPending,
    MonitoredArea,
    MonitoredAreasResponse,
    PassesResponse,
    Usage,
)


def test_monitored_area_reads_the_shape_the_server_sends():
    latest = {"date": "2026-12-01", "value": 0.31, "is_anomaly": False, "stac_item_id": "S2A_X"}
    page = MonitoredAreasResponse.model_validate(
        {
            "areas": [
                {
                    "area_id": "a1",
                    "name": "Berth 4",
                    "bbox": [1, 2, 3, 4],
                    "status": "active",
                    "metrics": [{"metric": "ndwi", "latest": latest}],
                }
            ],
            "limits": {"max_areas": None, "used": 1, "remaining": None},
            "metering": {"create": "free", "per_check_tokens": 0.5},
        }
    )
    area = next(iter(page))
    assert isinstance(area, MonitoredArea)
    assert area.area_id == "a1"
    assert area.metrics[0]["latest"]["value"] == 0.31
    assert page.limits is not None and page.limits["remaining"] is None
    assert not area.model_extra and not page.model_extra


def test_usage_reads_the_pass_in_force():
    body = {
        "tokens": {"allocation": 100, "used": 1, "remaining": 99},
        "plan": {"api_llm_access": True},
    }
    assert Usage.model_validate({**body, "pass": None}).pass_ is None
    usage = Usage.model_validate(
        {**body, "pass": {"covers": ["viirs"], "expires_at": "2026-12-15T00:00:00Z"}}
    )
    assert usage.pass_ is not None and usage.pass_.covers == ["viirs"]


def test_analyst_job_types_progress_and_quality():
    progress = {"stage": "synthesis", "completed_steps": 3, "total_steps": 6}
    pending = AnalystJobPending.model_validate(
        {
            "job_id": "j",
            "progress": progress,
            "estimated_charge": {"minimum": 5, "maximum": 123},
            "retry_after_seconds": 15,
        }
    )
    assert pending.estimated_charge == {"minimum": 5, "maximum": 123}
    assert not pending.model_extra
    job = AnalystJob.model_validate(
        {
            "job_id": "j",
            "status": "done",
            "progress": progress,
            "structured": {"claims": []},
            "result_quality": {"status": "partial"},
            "freshness": {"freshness_status": "fresh"},
            "idempotency_key": None,
            "result_schema_version": "1",
            "chargeable": False,
        }
    )
    assert job.result_quality == {"status": "partial"}
    assert not job.model_extra


def test_passes_meta_reads_the_counts_and_what_was_not_covered():
    page = PassesResponse.model_validate(
        {
            "passes": [
                {
                    "satellite": "SENTINEL-1A",
                    "incidence_deg": 36.2,
                    "acquisition_history": {"state": "on_observed_cycle", "lookback_days": 60},
                }
            ],
            "meta": {
                "target": {"lat": 26.5, "lon": 56.2},
                "total_passes": 14,
                "by_family": {"sentinel-1": 14},
                "not_covered": ["alos-2"],
                "geometry_only": True,
                "tokens": {"charged": 1, "remaining": 99, "used_before": 0, "used_after": 1},
            },
        }
    )
    assert page.meta is not None
    assert page.meta.total_passes == 14 and page.meta.by_family == {"sentinel-1": 14}
    assert page.meta.not_covered == ["alos-2"]
    assert page.passes[0].incidence_deg == 36.2
    assert page.tokens is not None and page.tokens.used_after == 1
    assert not page.meta.model_extra and not page.passes[0].model_extra
