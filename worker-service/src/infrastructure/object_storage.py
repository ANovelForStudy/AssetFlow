"""S3 adapter used to read originals and write previews."""

from io import BytesIO

from botocore.exceptions import ClientError
from mypy_boto3_s3 import S3Client

from src.application.errors import OriginalMissingError


class ObjectStorage:
    """Store all original and generated binary objects in one configured bucket."""

    def __init__(self, client: S3Client, bucket_name: str) -> None:
        self._client = client
        self._bucket_name = bucket_name

    def download(self, key: str) -> bytes:
        """Read one object fully and release its HTTP connection."""
        try:
            response = self._client.get_object(Bucket=self._bucket_name, Key=key)
        except ClientError as error:
            if error.response.get("Error", {}).get("Code") in {"NoSuchKey", "404"}:
                raise OriginalMissingError(key) from error
            raise
        body = response["Body"]
        try:
            return body.read()
        finally:
            body.close()

    def remove(self, key: str) -> None:
        self._client.delete_object(Bucket=self._bucket_name, Key=key)

    def upload(self, *, key: str, data: bytes, content_type: str) -> None:
        """Write a deterministic preview object key for idempotent task execution."""
        self._client.put_object(
            Bucket=self._bucket_name,
            Key=key,
            Body=BytesIO(data),
            ContentType=content_type,
        )
