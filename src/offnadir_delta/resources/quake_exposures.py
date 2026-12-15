"""Quake exposures resource: earthquakes with registered facilities within a set distance.

A quake exposure is a **seismic record and distances** — not a report and not a satellite
measurement: an earthquake recorded by the U.S. Geological Survey with at least one registered
facility (port, base, airport, energy or nuclear site, dam, bridge) within a set distance of
the epicentre. The distance depends on the magnitude (``meta["definition"]``). Each record
carries ``earthquake`` (magnitude, depth, time, epicentre, the USGS event page), the
``radius_km`` applied, the nearest ``facilities`` with ``distance_km`` from the epicentre,
and ``facilities_total``.

It does not say how strongly any facility was shaken, or that it was damaged or stopped: the
radius decides what counts as near and is not an estimate of shaking. Earthquakes USGS itself
rates as significant are ordinary events and are not returned here.

Every record is also an event — ``event_id`` is the same id
``signals.list(categories=["quake_exposure"])`` returns.

Costs the same as a page of signals, and the same plan window applies.
"""

from __future__ import annotations

from ..models import QuakeExposure, QuakeExposuresResponse
from ._measured_records import AsyncMeasuredRecordsResource, MeasuredRecordsResource

_PATH = "/api/v1/quake-exposures"
_KEY = "quake_exposures"


class QuakeExposuresResource(MeasuredRecordsResource[QuakeExposure, QuakeExposuresResponse]):
    _path = _PATH
    _key = _KEY
    _page = QuakeExposuresResponse


class AsyncQuakeExposuresResource(
    AsyncMeasuredRecordsResource[QuakeExposure, QuakeExposuresResponse]
):
    _path = _PATH
    _key = _KEY
    _page = QuakeExposuresResponse
