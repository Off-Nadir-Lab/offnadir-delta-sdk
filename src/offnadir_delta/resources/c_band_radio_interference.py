"""C-band radio interference resource: interference ESA recorded in a Sentinel-1 radar acquisition.

A C-band radio interference record is a **satellite record, not a report**: ESA attaches a
radio-frequency-interference record to every Copernicus Sentinel-1 Level-1 product, burst by
burst. A record is made for one acquisition (one GRD scene, IW mode, VV) when at least one burst
had 10% or more of its lines affected in the time domain. Each record carries the scene
(``scene_id``, ``platform``, ``orbit_state``, ``relative_orbit``), the affected bursts
(``bursts_affected``, ``subswaths``, ``max_affected_lines_pct``, ``mean_affected_lines_pct``),
whether ESA mitigated the interference (``esa_mitigation``) and ``footprint`` — a GeoJSON
MultiPolygon of the affected bursts.

The footprint is where the radar was looking, not where the transmitter is: it lies somewhere
along the strip, possibly outside the imaged swath, and the record does not say what transmitted.
``meta["definition"]`` carries the threshold in use.

Every record is also an event — ``event_id`` is the same id
``signals.list(categories=["c_band_interference"])`` returns.

Costs the same as a page of signals, and the same plan window applies.
"""

from __future__ import annotations

from ..models import CBandRadioInterference, CBandRadioInterferenceResponse
from ._measured_records import AsyncMeasuredRecordsResource, MeasuredRecordsResource

_PATH = "/api/v1/c-band-radio-interference"
_KEY = "c_band_radio_interference"


class CBandRadioInterferenceResource(MeasuredRecordsResource[CBandRadioInterference, CBandRadioInterferenceResponse]):
    _path = _PATH
    _key = _KEY
    _page = CBandRadioInterferenceResponse


class AsyncCBandRadioInterferenceResource(AsyncMeasuredRecordsResource[CBandRadioInterference, CBandRadioInterferenceResponse]):
    _path = _PATH
    _key = _KEY
    _page = CBandRadioInterferenceResponse
