# Changelog

All notable changes to this project are documented here. This project adheres to
[Semantic Versioning](https://semver.org/).

## [0.1.0] - 2026-07-15

Initial release.

### Added
- Sync `Client` and async `AsyncClient` over `httpx`.
- Resources: `signals` (`list`, `iterate`, `stats`, `hotspots`), `imagery` (`search`),
  `usage`, `brief`, `intelligence` (`assess`, `analyst`).
- Typed Pydantic v2 response models (forward-compatible with additive API fields).
- Automatic cursor pagination, retry-with-backoff (honoring `Retry-After`), and a uniform
  exception hierarchy mapped from the API's `{error, code, requestId}` contract.
- `McpClient` / `AsyncMcpClient` for the JSON-RPC MCP endpoint (static API-key auth).
