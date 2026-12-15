import json

import httpx
import pytest
import respx

from offnadir_delta import McpClient
from offnadir_delta.mcp import McpError

MCP_URL = "https://api.test/api/v1/mcp"
API_KEY = "ond_" + "0" * 48


def _mcp():
    return McpClient(api_key=API_KEY, url=MCP_URL)


@respx.mock
def test_list_tools():
    respx.post(MCP_URL).mock(
        return_value=httpx.Response(
            200,
            json={"jsonrpc": "2.0", "id": 1,
                  "result": {"tools": [{"name": "query_signals"}, {"name": "ask_analyst"}]}},
        )
    )
    with _mcp() as mcp:
        tools = mcp.list_tools()
    assert [t["name"] for t in tools] == ["query_signals", "ask_analyst"]


@respx.mock
def test_call_tool_payload():
    route = respx.post(MCP_URL).mock(
        return_value=httpx.Response(
            200,
            json={"jsonrpc": "2.0", "id": 1,
                  "result": {"content": [{"type": "text", "text": "{}"}]}},
        )
    )
    with _mcp() as mcp:
        mcp.call_tool("query_signals", {"bbox": [22, 44, 40, 53], "recency": "24h"})

    body = json.loads(route.calls.last.request.content)
    assert body["method"] == "tools/call"
    assert body["params"]["name"] == "query_signals"
    assert body["params"]["arguments"]["recency"] == "24h"
    # Auth + protocol headers present.
    assert route.calls.last.request.headers["x-api-key"] == API_KEY
    assert route.calls.last.request.headers["mcp-protocol-version"] == "2025-06-18"


@respx.mock
def test_rpc_error_raised():
    respx.post(MCP_URL).mock(
        return_value=httpx.Response(
            200,
            json={"jsonrpc": "2.0", "id": 1,
                  "error": {"code": -32602, "message": "invalid params"}},
        )
    )
    with _mcp() as mcp:
        with pytest.raises(McpError) as exc:
            mcp.call_tool("query_signals", {})
    assert exc.value.code == -32602
