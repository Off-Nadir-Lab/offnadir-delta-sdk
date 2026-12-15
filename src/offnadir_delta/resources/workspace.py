"""Workspace resource: the map assets this account owns.

A layer set is a named map configuration saved in the app; an uploaded layer is a
GeoJSON or GeoTIFF the user brought in themselves. Both are FREE to read — nothing
here runs a model or touches satellite data.

Reading only, deliberately. Building a layer set means arranging layers on a map, and
uploading is a multipart file transfer; neither belongs on a JSON API. Deleting is
irreversible and is kept in the app. What was missing — and what this fixes — is that
the assets were invisible from outside the map, so an API caller and the Agent both
behaved as though the account had none.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional

if TYPE_CHECKING:
    from ..client import AsyncClient, Client

_LAYER_SETS = "/api/v1/layer-sets"
_UPLOADS = "/api/v1/uploads"


def _limit_params(limit: Optional[int]) -> dict[str, Any]:
    return {} if limit is None else {"limit": limit}


class WorkspaceResource:
    def __init__(self, client: "Client") -> None:
        self._client = client

    def list_layer_sets(self, *, limit: Optional[int] = None) -> dict[str, Any]:
        """The map configurations saved on this account, most recently changed first (free)."""
        return self._client._request("GET", _LAYER_SETS, params=_limit_params(limit))

    def get_layer_set(self, layer_set_id: str) -> dict[str, Any]:
        """One saved configuration (free).

        The serialized layer tree is internal and not returned.
        """
        return self._client._request("GET", f"{_LAYER_SETS}/{layer_set_id}")

    def list_uploads(self, *, limit: Optional[int] = None) -> dict[str, Any]:
        """Data uploaded to the map, newest first, plus the accepted formats (free)."""
        return self._client._request("GET", _UPLOADS, params=_limit_params(limit))


class AsyncWorkspaceResource:
    def __init__(self, client: "AsyncClient") -> None:
        self._client = client

    async def list_layer_sets(self, *, limit: Optional[int] = None) -> dict[str, Any]:
        return await self._client._request("GET", _LAYER_SETS, params=_limit_params(limit))

    async def get_layer_set(self, layer_set_id: str) -> dict[str, Any]:
        return await self._client._request("GET", f"{_LAYER_SETS}/{layer_set_id}")

    async def list_uploads(self, *, limit: Optional[int] = None) -> dict[str, Any]:
        return await self._client._request("GET", _UPLOADS, params=_limit_params(limit))
