"""Typed response models.

Every model sets ``extra="allow"`` because the API's public field contract is
**additive-only**: the server may add new fields at any time, and an older SDK
must not break when it sees them. Access newly-added fields via ``model_extra``
or upgrade the SDK to get typed attributes.
"""

from __future__ import annotations

from typing import Any, Dict, Iterator, List, Optional

from pydantic import BaseModel, ConfigDict


class _Model(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)


class TokenInfo(_Model):
    """Token accounting returned by metered endpoints.

    ``remaining`` is the wallet balance and can be fractional (metered LLM usage
    debits partial tokens); ``charged`` for a request is a whole number.
    """

    charged: int
    remaining: Optional[float] = None


class Actors(_Model):
    actor1: Optional[str] = None
    actor2: Optional[str] = None


class Collection(_Model):
    """Remote-sensing collection recommendation attached to a signal."""

    rs_level: Optional[str] = None
    rs_sensor: Optional[str] = None
    rs_target: Optional[str] = None
    rs_reason: Optional[str] = None
    rs_niirs: Optional[str] = None  # e.g. "NIIRS 5", "NIIRS 2-4", or "N/A"
    rs_analysis: Optional[str] = None


class Signal(_Model):
    """A single geolocated event signal."""

    id: Optional[int] = None
    event_date: Optional[str] = None
    category: Optional[str] = None
    event_type: Optional[str] = None
    tags: Optional[List[str]] = None
    title: Optional[str] = None
    summary: Optional[str] = None
    location: Optional[str] = None
    country_code: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    severity_score: Optional[float] = None
    geoint_score: Optional[float] = None
    escalation_trend: Optional[str] = None
    threat_vector: Optional[str] = None
    impact_scope: Optional[str] = None
    cross_border_risk: Optional[bool] = None
    # AI-enrichment fields: the named target (e.g. "civilian infrastructure") or None,
    # and a qualitative confidence label (e.g. "high"/"medium"), not a boolean/number.
    infrastructure_target: Optional[str] = None
    confidence: Optional[str] = None
    goldstein_scale: Optional[float] = None
    avg_tone: Optional[float] = None
    actors: Optional[Actors] = None
    num_mentions: Optional[int] = None
    num_sources: Optional[int] = None
    source_url: Optional[str] = None
    market_impact: Optional[List[str]] = None  # list of affected market tags, e.g. ["defense"]
    market_note: Optional[str] = None
    collection: Optional[Collection] = None


class SignalsMeta(_Model):
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    bbox: Optional[List[float]] = None
    categories: Optional[List[str]] = None
    markets: Optional[List[str]] = None
    min_severity: Optional[float] = None
    escalating: bool = False
    sort: Optional[str] = None
    count: int = 0
    next_cursor: Optional[str] = None
    has_more: bool = False
    tokens: Optional[TokenInfo] = None


class SignalsPage(_Model):
    meta: SignalsMeta
    signals: List[Signal] = []

    def __iter__(self) -> Iterator[Signal]:  # type: ignore[override]
        return iter(self.signals)

    def __len__(self) -> int:
        return len(self.signals)


class AggMeta(_Model):
    """Shared metadata for aggregate (stats/hotspots) responses."""

    start_date: Optional[str] = None
    end_date: Optional[str] = None
    bbox: Optional[List[float]] = None
    categories: Optional[List[str]] = None
    tokens: Optional[TokenInfo] = None


class CategoryCount(_Model):
    category: Optional[str] = None
    count: int = 0


class DayCount(_Model):
    date: Optional[str] = None
    count: int = 0


class Stats(_Model):
    by_category: List[CategoryCount] = []
    by_day: List[DayCount] = []


class StatsMeta(AggMeta):
    total: int = 0


class StatsResponse(_Model):
    meta: StatsMeta
    stats: Stats


class Hotspot(_Model):
    lat: float
    lng: float
    count: int = 0
    max_severity: Optional[float] = None
    categories: List[str] = []


class HotspotsMeta(AggMeta):
    precision: Optional[float] = None
    point_count: Optional[int] = None
    min_severity: Optional[float] = None


class HotspotsResponse(_Model):
    meta: HotspotsMeta
    hotspots: List[Hotspot] = []

    def __iter__(self) -> Iterator[Hotspot]:  # type: ignore[override]
        return iter(self.hotspots)

    def __len__(self) -> int:
        return len(self.hotspots)


class Scene(_Model):
    """A satellite scene from a STAC catalog (metadata only, no image bytes)."""

    id: Optional[str] = None
    collection: Optional[str] = None
    datetime: Optional[str] = None
    bbox: Optional[List[float]] = None
    geometry: Optional[Dict[str, Any]] = None
    cloud_cover: Optional[float] = None
    platform: Optional[str] = None
    constellation: Optional[str] = None
    polarizations: Optional[List[str]] = None
    preview: Optional[str] = None


class ImageryMeta(_Model):
    collection: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    bbox: Optional[List[float]] = None
    count: int = 0
    tokens: Optional[TokenInfo] = None


class ImageryResponse(_Model):
    meta: ImageryMeta
    scenes: List[Scene] = []

    def __iter__(self) -> Iterator[Scene]:  # type: ignore[override]
        return iter(self.scenes)

    def __len__(self) -> int:
        return len(self.scenes)


class WeatherDay(_Model):
    """One day's optical-viewing outlook (all cloud fields are percentages 0-100)."""

    date: Optional[str] = None
    overpass_cloud_cover_pct: Optional[float] = None
    daytime_cloud_cover_mean_pct: Optional[float] = None
    daytime_cloud_cover_min_pct: Optional[float] = None
    daytime_low_mid_cloud_pct: Optional[float] = None
    best_clear_hour_local: Optional[int] = None
    precipitation_mm: Optional[float] = None
    min_visibility_m: Optional[float] = None
    optical_verdict: Optional[str] = None


class WeatherMeta(_Model):
    lat: Optional[float] = None
    lon: Optional[float] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    source: Optional[str] = None
    timezone: Optional[str] = None
    tokens: Optional[TokenInfo] = None


class Weather(_Model):
    days: List[WeatherDay] = []
    best_optical_day: Optional[str] = None
    note: Optional[str] = None
    #: Mandatory CC BY 4.0 credit (Open-Meteo) — surface it wherever the data is shown.
    attribution: Optional[str] = None


class WeatherResponse(_Model):
    meta: WeatherMeta
    weather: Weather

    def __iter__(self) -> Iterator[WeatherDay]:  # type: ignore[override]
        return iter(self.weather.days)

    def __len__(self) -> int:
        return len(self.weather.days)


class UsageTokens(_Model):
    allocation: Optional[int] = None
    used: Optional[float] = None
    remaining: Optional[float] = None


class UsagePlan(_Model):
    api_llm_access: bool = False


class Usage(_Model):
    tokens: UsageTokens
    plan: UsagePlan


class Brief(_Model):
    """The daily World Brief (free endpoint). ``brief`` shape is server-defined."""

    brief: Any = None


class Assessment(_Model):
    """Result of an AI assessment of a signal (Pro plan)."""

    kind: Optional[str] = None
    cached: bool = False
    model: Optional[str] = None
    content: Optional[str] = None
    meta: Optional[AggMeta] = None

    @property
    def tokens(self) -> Optional[TokenInfo]:
        return self.meta.tokens if self.meta else None


class AnalystBrief(_Model):
    """Result of an analyst question (Pro plan, metered 5-45 tokens)."""

    brief: Optional[str] = None
    meta: Optional[AggMeta] = None

    @property
    def tokens(self) -> Optional[TokenInfo]:
        return self.meta.tokens if self.meta else None
