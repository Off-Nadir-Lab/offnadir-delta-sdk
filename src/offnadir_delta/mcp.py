"""Minimal MCP (Model Context Protocol) client for ``POST /api/v1/mcp``.

The endpoint is a stateless, JSON-RPC 2.0 Streamable-HTTP MCP server. This
client speaks the request/response subset (no SSE streaming, no sessions),
which is all the server uses. It authenticates with the same ``ond_`` API key
as the REST client (static API-key mode). Interactive OAuth 2.1 connections
(e.g. from claude.ai) are handled by MCP hosts directly and are out of scope
here.

Tools (MCP serves the conversational subset — 22 tools, 23 with the weather licence):
``query_signals`` (digest rows, 50 per page at most), ``get_event_thread``,
``query_developments``, ``get_world_brief``, ``search_imagery`` (digest scenes),
``plan_event_imagery``, ``rank_imaging_priority``, ``predict_satellite_passes``,
``assess_weather_observability`` (only listed when the server has a commercial weather
licence), ``assess_signal`` (metered), ``ask_analyst`` (metered), ``get_analyst_job``,
the Watchlist tools ``list_watches``, ``list_notifications`` (what changed, with read state —
reading does not mark anything read), ``get_watch``, ``create_watch``, ``update_watch``,
``delete_watch`` and ``add_note`` (free), ``search_entities``, ``get_entity`` and
``get_related_events`` (the relations recorded for one event — 1 token each),
``get_vessel`` (where a warship, aircraft type or ground unit was reported — free), and ``get_usage``. What each
tool may do follows the key owner's plan (a refusal carries ``denial`` naming the plan
that opens it), and metered calls spend tokens. ``ask_analyst`` is hybrid-async: a long
run returns a ``job_id`` — fetch it with ``get_analyst_job`` or call again with the same
``idempotencyKey`` (no second charge).

List tools return digests plus ``full_records`` — the same query as a REST URL and an SDK
call. Everything else is on the REST client, not MCP: monitored areas
(``client.monitoring``), standing orders (``client.standing_orders``), saved layer sets and
uploads (``client.workspace``), elevation and terrain (``client.elevation``,
``client.terrain``), index series (``client.index_series``), ship detection
(``client.ships``), note deletion
(``client.watches.delete_note``), marking notifications read
(``client.notifications.mark_read``) and the observability survey
(``client.collection.observability``). A call to one of those over MCP returns
``code: "api_only"`` naming its REST operation.
Resources: ``brief://latest``, ``brief://{date}``, ``signals://schema``,
``usage://current``, ``status://current``, ``watch://{watch_id}``.
The server serves no prompts.
"""

from __future__ import annotations

import itertools
import os
from typing import Any, Mapping, Optional

import httpx

from ._transport import build_headers, wrap_transport_error
from ._version import __version__
from .errors import APIStatusError, OffnadirError

DEFAULT_MCP_URL = "https://offnadir-delta.com/api/v1/mcp"
PROTOCOL_VERSION = "2025-06-18"
_ENV_KEYS = ("OFFNADIR_DELTA_API_KEY", "OFFNADIR_API_KEY")
_CLIENT_INFO = {"name": "offnadir-delta-python", "version": __version__}


def _resolve_api_key(api_key: Optional[str]) -> str:
    if api_key:
        return api_key
    for name in _ENV_KEYS:
        value = os.environ.get(name)
        if value:
            return value
    raise OffnadirError(
        "No API key provided. Pass api_key=... or set the "
        f"{_ENV_KEYS[0]} environment variable."
    )


class McpError(OffnadirError):
    """A JSON-RPC error returned by the MCP server."""

    def __init__(self, code: int, message: str, data: Any = None) -> None:
        super().__init__(f"MCP error {code}: {message}")
        self.code = code
        self.message = message
        self.data = data


def _build_payload(
    counter: "itertools.count[int]", method: str, params: Optional[dict[str, Any]]
) -> dict[str, Any]:
    payload: dict[str, Any] = {"jsonrpc": "2.0", "id": next(counter), "method": method}
    if params is not None:
        payload["params"] = params
    return payload


def _parse_rpc(response: httpx.Response) -> Any:
    if not response.is_success:
        body: Optional[dict[str, Any]]
        try:
            parsed = response.json()
            body = parsed if isinstance(parsed, dict) else None
        except ValueError:
            body = None
        raise APIStatusError(
            (body or {}).get("error", f"HTTP {response.status_code}"),
            status_code=response.status_code,
            body=body,
        )
    data = response.json()
    if isinstance(data, dict) and "error" in data and data["error"]:
        err = data["error"]
        raise McpError(err.get("code", -1), err.get("message", "unknown"), err.get("data"))
    return data.get("result") if isinstance(data, dict) else data


class _McpBase:
    def __init__(self, api_key: Optional[str], url: str) -> None:
        self._api_key = _resolve_api_key(api_key)
        self._url = url
        self._counter: "itertools.count[int]" = itertools.count(1)
        self._headers = {
            **build_headers(self._api_key),
            "Content-Type": "application/json",
            "MCP-Protocol-Version": PROTOCOL_VERSION,
        }


class McpClient(_McpBase):
    """Synchronous MCP client.

    Example::

        with McpClient(api_key="ond_...") as mcp:
            mcp.initialize()
            print([t["name"] for t in mcp.list_tools()])
            result = mcp.call_tool("query_signals", {"bbox": [22, 44, 40, 53], "recency": "24h"})
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        url: str = DEFAULT_MCP_URL,
        timeout: float = 120.0,
        http_client: Optional[httpx.Client] = None,
    ) -> None:
        super().__init__(api_key, url)
        self._owns_http = http_client is None
        self._http = http_client or httpx.Client(timeout=timeout)

    def request(self, method: str, params: Optional[dict[str, Any]] = None) -> Any:
        payload = _build_payload(self._counter, method, params)
        try:
            response = self._http.post(self._url, json=payload, headers=self._headers)
        except httpx.HTTPError as exc:
            raise wrap_transport_error(exc) from exc
        return _parse_rpc(response)

    def initialize(self) -> Any:
        return self.request(
            "initialize",
            {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": _CLIENT_INFO,
            },
        )

    def ping(self) -> Any:
        return self.request("ping")

    def list_tools(self) -> Any:
        return self.request("tools/list").get("tools", [])

    def call_tool(self, name: str, arguments: Optional[Mapping[str, Any]] = None) -> Any:
        return self.request("tools/call", {"name": name, "arguments": dict(arguments or {})})

    def list_resources(self) -> Any:
        return self.request("resources/list").get("resources", [])

    def read_resource(self, uri: str) -> Any:
        return self.request("resources/read", {"uri": uri})

    def close(self) -> None:
        if self._owns_http:
            self._http.close()

    def __enter__(self) -> "McpClient":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


class AsyncMcpClient(_McpBase):
    """Asynchronous MCP client."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        url: str = DEFAULT_MCP_URL,
        timeout: float = 120.0,
        http_client: Optional[httpx.AsyncClient] = None,
    ) -> None:
        super().__init__(api_key, url)
        self._owns_http = http_client is None
        self._http = http_client or httpx.AsyncClient(timeout=timeout)

    async def request(self, method: str, params: Optional[dict[str, Any]] = None) -> Any:
        payload = _build_payload(self._counter, method, params)
        try:
            response = await self._http.post(self._url, json=payload, headers=self._headers)
        except httpx.HTTPError as exc:
            raise wrap_transport_error(exc) from exc
        return _parse_rpc(response)

    async def initialize(self) -> Any:
        return await self.request(
            "initialize",
            {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": _CLIENT_INFO,
            },
        )

    async def ping(self) -> Any:
        return await self.request("ping")

    async def list_tools(self) -> Any:
        return (await self.request("tools/list")).get("tools", [])

    async def call_tool(self, name: str, arguments: Optional[Mapping[str, Any]] = None) -> Any:
        return await self.request("tools/call", {"name": name, "arguments": dict(arguments or {})})

    async def list_resources(self) -> Any:
        return (await self.request("resources/list")).get("resources", [])

    async def read_resource(self, uri: str) -> Any:
        return await self.request("resources/read", {"uri": uri})

    async def close(self) -> None:
        if self._owns_http:
            await self._http.aclose()

    async def __aenter__(self) -> "AsyncMcpClient":
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.close()
