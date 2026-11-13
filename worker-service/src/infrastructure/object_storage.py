"""S3 adapter used to read originals and write previews."""

from io import BytesIO
from typing import cast

from botocore.client import BaseClient
from botocore.response import StreamingBody


class ObjectStorage:
    """Store all original and generated binary objects in one configured bucket."""

    def __init__(self, client: BaseClient, bucket_name: str) -> None:
        self._client = client
        self._bucket_name = bucket_name

    def download(self, key: str) -> bytes:
        """Read one object fully and release its HTTP connection."""
        response = self._client.get_object(Bucket=self._bucket_name, Key=key)
        body = response["Body"]
        if not isinstance(body, StreamingBody):
            raise TypeError("S3 response body is not a streaming object")
        return cast("bytes", body.read())

    def upload(self, *, key: str, data: bytes, content_type: str) -> None:
        """Write a deterministic preview object key for idempotent task execution."""
        self._client.put_object(
            Bucket=self._bucket_name,
            Key=key,
            Body=BytesIO(data),
            ContentType=content_type,
        )
