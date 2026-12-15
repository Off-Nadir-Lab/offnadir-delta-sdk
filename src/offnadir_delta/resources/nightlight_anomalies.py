"""Night-light anomalies resource: city night lights below half of their own usual level.

A night-light anomaly is a **measurement, not a report**: on a night, the lights measured by
satellite (NASA Black Marble, VIIRS) over one of a fixed list of cities were below half of that
city's own usual level. Each record carries the city, the nights of the drop, the level against
usual (``ratio_to_usual`` / ``percent_of_usual``), how much of the city's box was observed,
and whether the value is ``provisional`` (near-real-time product — it can change when the
standard product arrives about nine days later). Nightly brightness values are not returned.

It never states a cause: a power cut, an evacuation or damage lowers the level, and so does
leftover error from cloud, smoke or the moonlight correction. A night is judged only when
enough of the box could be observed, so a night with no record was not necessarily normal.
``meta["definition"]`` carries the thresholds in use.

The same response lists every monitored city in ``cities`` (model ``NightlightCity``), anomaly
or not: its ``status`` (``usual`` / ``below`` / ``not_judged`` with a ``reason``), the latest
judged night as a share of the city's own usual level, and the recent nights. It is the same
on every page and is not filtered by ``bbox`` or dates; ``page.below`` picks the cities whose
latest judged night was below half of the usual level. On a plan without the full event detail
the cities are still listed, with the level withheld.

Every record is also an event — ``event_id`` is the same id
``signals.list(categories=["nightlight_anomaly"])`` returns, so the event methods work on it.

Costs the same as a page of signals, and the same plan window applies.
"""

from __future__ import annotations

from ..models import NightlightAnomaliesResponse, NightlightAnomaly
from ._measured_records import AsyncMeasuredRecordsResource, MeasuredRecordsResource

_PATH = "/api/v1/nightlight-anomalies"
_KEY = "nightlight_anomalies"


class NightlightAnomaliesResource(
    MeasuredRecordsResource[NightlightAnomaly, NightlightAnomaliesResponse]
):
    _path = _PATH
    _key = _KEY
    _page = NightlightAnomaliesResponse


class AsyncNightlightAnomaliesResource(
    AsyncMeasuredRecordsResource[NightlightAnomaly, NightlightAnomaliesResponse]
):
    _path = _PATH
    _key = _KEY
    _page = NightlightAnomaliesResponse
