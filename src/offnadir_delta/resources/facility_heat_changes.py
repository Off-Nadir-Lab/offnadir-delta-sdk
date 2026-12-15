"""Facility heat changes resource: heat at a facility or persistent heat source well above its own usual level.

A facility heat change is a **measurement, not a report**: Copernicus Sentinel-2 measured the
shortwave-infrared heat in a 2.4 km square around a persistent heat source — a registered
facility near a heat source satellites detect on most nights, or such a heat source with no
facility within 2 km — well above that place's own clear passes of the previous 90 days.
Each record carries the nearest registered ``facility`` (or the nearest town in ``place``),
the pass (``sensed_at``, ``scene_id``), ``hot_pixels``, the radiance against usual
(``ratio_to_usual``, ``modified_z``) and how much of the background was cloud.

It does not state a cause — a fire, a flare, a restart or more production all raise the heat —
and the facility named is the nearest registered one, not necessarily the source of the heat.
``meta["definition"]`` carries the thresholds in use.

Every record is also an event — ``event_id`` is the same id
``signals.list(categories=["facility_heat_change"])`` returns.

Costs the same as a page of signals, and the same plan window applies.
"""

from __future__ import annotations

from ..models import FacilityHeatChange, FacilityHeatChangesResponse
from ._measured_records import AsyncMeasuredRecordsResource, MeasuredRecordsResource

_PATH = "/api/v1/facility-heat-changes"
_KEY = "facility_heat_changes"


class FacilityHeatChangesResource(MeasuredRecordsResource[FacilityHeatChange, FacilityHeatChangesResponse]):
    _path = _PATH
    _key = _KEY
    _page = FacilityHeatChangesResponse


class AsyncFacilityHeatChangesResource(AsyncMeasuredRecordsResource[FacilityHeatChange, FacilityHeatChangesResponse]):
    _path = _PATH
    _key = _KEY
    _page = FacilityHeatChangesResponse
