"""Private Elasticsearch HTTP adapter with typed response validation."""

from uuid import UUID

import httpx
import msgspec

from src.contexts.asset.application.search import SearchUnavailableError

INDEX = "assetflow-assets-v1"


class Hit(msgspec.Struct):
    identifier: UUID = msgspec.field(name="_id")


class Hits(msgspec.Struct):
    hits: list[Hit]


class SearchResponse(msgspec.Struct):
    hits: Hits


class ElasticsearchSearch:
    def __init__(self, client: httpx.AsyncClient) -> None:
        self.client = client

    async def ensure_index(self) -> None:
        response = await self.client.head(f"/{INDEX}")
        if response.status_code == httpx.codes.NOT_FOUND:
            response = await self.client.put(
                f"/{INDEX}",
                json={
                    "settings": {"number_of_shards": 1, "number_of_replicas": 0},
                    "mappings": {
                        "properties": {
                            "owner_id": {"type": "keyword"},
                            "filename": {"type": "search_as_you_type"},
                            "content_type": {"type": "keyword"},
                        }
                    },
                },
            )
            if (
                response.status_code == httpx.codes.BAD_REQUEST
                and "resource_already_exists_exception" in response.text
            ):
                return
        response.raise_for_status()

    async def find(
        self, owner_id: UUID, text: str, limit: int, offset: int
    ) -> list[UUID]:
        return await self._find(
            {"term": {"owner_id": str(owner_id)}}, text, limit, offset
        )

    async def find_allowed(
        self, identifiers: list[UUID], text: str, limit: int, offset: int
    ) -> list[UUID]:
        if not identifiers:
            return []
        return await self._find(
            {"ids": {"values": [str(value) for value in identifiers]}},
            text,
            limit,
            offset,
        )

    async def _find(
        self, scope: dict[str, object], text: str, limit: int, offset: int
    ) -> list[UUID]:
        try:
            response = await self.client.post(
                f"/{INDEX}/_search",
                json={
                    "size": limit,
                    "from": offset,
                    "_source": False,
                    "query": {
                        "bool": {
                            "filter": [scope],
                            "must": [
                                {
                                    "multi_match": {
                                        "query": text,
                                        "type": "bool_prefix",
                                        "fields": [
                                            "filename",
                                            "filename._2gram",
                                            "filename._3gram",
                                        ],
                                    }
                                }
                            ],
                        }
                    },
                },
            )
            response.raise_for_status()
            parsed = msgspec.json.decode(response.content, type=SearchResponse)
        except (httpx.HTTPError, msgspec.DecodeError) as error:
            raise SearchUnavailableError("Search unavailable") from error
        return [hit.identifier for hit in parsed.hits.hits]
