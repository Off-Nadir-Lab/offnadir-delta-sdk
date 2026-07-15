"""Official Python SDK for the Off-Nadir Delta geospatial event-intelligence API.

Quickstart::

    from offnadir_delta import Client

    with Client(api_key="ond_...") as client:
        page = client.signals.list(bbox=[22, 44, 40, 53], days=7, min_severity=5)
        for signal in page.signals:
            print(signal.event_date, signal.title, signal.severity_score)
"""

from __future__ import annotations

from ._transport import RateLimit
from ._version import __version__
from .client import AsyncClient, Client
from .errors import (
    APIConnectionError,
    APIError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    InsufficientTokensError,
    InvalidRequestError,
    NotFoundError,
    OffnadirError,
    PermissionDeniedError,
    RateLimitError,
)
from .mcp import AsyncMcpClient, McpClient, McpError
from .models import (
    AnalystBrief,
    Assessment,
    Brief,
    Hotspot,
    HotspotsResponse,
    ImageryResponse,
    Scene,
    Signal,
    SignalsMeta,
    SignalsPage,
    Stats,
    StatsResponse,
    TokenInfo,
    Usage,
    Weather,
    WeatherDay,
    WeatherResponse,
)

__all__ = [
    "__version__",
    # Clients
    "Client",
    "AsyncClient",
    "McpClient",
    "AsyncMcpClient",
    "RateLimit",
    # Models
    "Signal",
    "SignalsPage",
    "SignalsMeta",
    "StatsResponse",
    "Stats",
    "HotspotsResponse",
    "Hotspot",
    "ImageryResponse",
    "Scene",
    "WeatherResponse",
    "Weather",
    "WeatherDay",
    "Usage",
    "Brief",
    "Assessment",
    "AnalystBrief",
    "TokenInfo",
    # Errors
    "OffnadirError",
    "APIConnectionError",
    "APITimeoutError",
    "APIStatusError",
    "AuthenticationError",
    "PermissionDeniedError",
    "InvalidRequestError",
    "NotFoundError",
    "InsufficientTokensError",
    "RateLimitError",
    "APIError",
    "McpError",
]
