"""Cyclone exposures resource: registered places inside a tropical cyclone's forecast wind radii.

A cyclone exposure is an **official forecast applied to registered places** — not an
observation and not a satellite measurement: an active tropical cyclone whose
tropical-storm-force (34-knot) wind radii, in the U.S. National Hurricane Center forecast
advisory, cover registered facilities or straits now or within 48 hours. Each record carries
the ``storm``, the ``advisory`` (with its url), the ``centre``, the wind radii as issued,
``forecast_positions``, and the places inside — ``places_inside_now`` and
``places_inside_forecast``. Every field named ``forecast_*`` is a forecast value.

A radius is the largest expected anywhere in its quadrant, so being inside one does not mean
34-knot winds will occur at that place, and the record does not establish damage. It is not an
official forecast or warning — read the advisory for that. It covers the **Atlantic,
eastern Pacific and central Pacific only**: no record for a region elsewhere does not mean no
cyclone.

Every record is also an event — ``event_id`` is the same id
``signals.list(categories=["cyclone_exposure"])`` returns. One record per storm, replaced
with each advisory.

Costs the same as a page of signals, and the same plan window applies.
"""

from __future__ import annotations

from ..models import CycloneExposure, CycloneExposuresResponse
from ._measured_records import AsyncMeasuredRecordsResource, MeasuredRecordsResource

_PATH = "/api/v1/cyclone-exposures"
_KEY = "cyclone_exposures"


class CycloneExposuresResource(MeasuredRecordsResource[CycloneExposure, CycloneExposuresResponse]):
    _path = _PATH
    _key = _KEY
    _page = CycloneExposuresResponse


class AsyncCycloneExposuresResource(
    AsyncMeasuredRecordsResource[CycloneExposure, CycloneExposuresResponse]
):
    _path = _PATH
    _key = _KEY
    _page = CycloneExposuresResponse
