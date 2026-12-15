"""SO2 anomalies resource: sulfur dioxide above the local background around a volcano.

An SO2 anomaly is a **measurement, not a report**: sulfur dioxide measured by Copernicus
Sentinel-5P clearly above the local background around a volcano with a recent volcanic ash
advisory. Each record carries the volcano, ``sensed_at``, the largest column near it
(``peak_du``, Dobson Units), the background and its spread, how many pixels stood out against
how many the background would predict, and the ``granule`` the values were read from.

It does not give the size of an eruption, the height of a plume or whether ash was present, and
sulfur dioxide also comes from smelters and power plants. No record on a day does not mean the
volcano was quiet — cloud, viewing geometry and weak emission hide it.
``meta["definition"]`` carries the thresholds in use.

Every record is also an event — ``event_id`` is the same id
``signals.list(categories=["so2_anomaly"])`` returns. The ash advisory for the same volcano is
a separate event; ``related_events`` lists it only when a relation between the two has been
stored.

Costs the same as a page of signals, and the same plan window applies.
"""

from __future__ import annotations

from ..models import So2AnomaliesResponse, So2Anomaly
from ._measured_records import AsyncMeasuredRecordsResource, MeasuredRecordsResource

_PATH = "/api/v1/so2-anomalies"
_KEY = "so2_anomalies"


class So2AnomaliesResource(MeasuredRecordsResource[So2Anomaly, So2AnomaliesResponse]):
    _path = _PATH
    _key = _KEY
    _page = So2AnomaliesResponse


class AsyncSo2AnomaliesResource(AsyncMeasuredRecordsResource[So2Anomaly, So2AnomaliesResponse]):
    _path = _PATH
    _key = _KEY
    _page = So2AnomaliesResponse
