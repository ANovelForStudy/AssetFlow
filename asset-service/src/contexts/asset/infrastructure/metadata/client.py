"""MongoDB adapter owned exclusively by asset-service."""

from uuid import UUID

import msgspec
from pymongo.asynchronous.collection import AsyncCollection
from pymongo.errors import PyMongoError

from src.contexts.asset.application.analysis import Analysis
from src.contexts.asset.application.metadata import MetadataUnavailableError


class MongoMetadata:
    def __init__(self, collection: AsyncCollection[dict[str, object]]) -> None:
        self.collection = collection

    async def get(self, asset_id: UUID) -> Analysis | None:
        try:
            document = await self.collection.find_one({"_id": str(asset_id)})
        except PyMongoError as error:
            raise MetadataUnavailableError from error
        if document is None:
            return None
        return msgspec.convert(document["analysis"], type=Analysis)

    async def project(self, asset_id: UUID, body: bytes | None) -> None:
        if body is None:
            await self.collection.delete_one({"_id": str(asset_id)})
        else:
            analysis = msgspec.json.decode(body, type=dict[str, object])
            await self.collection.replace_one(
                {"_id": str(asset_id)},
                {"_id": str(asset_id), "analysis": analysis},
                upsert=True,
            )
