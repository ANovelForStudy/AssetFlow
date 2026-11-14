"""Asymmetric access-token signing and strict verification."""

import base64
import hashlib
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID, uuid4

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey
from pydantic import BaseModel, ConfigDict

from src.contexts.identity.application.contracts import Principal
from src.contexts.identity.application.errors import AuthenticationError
from src.setup.settings import Settings


class Claims(BaseModel):
    """Validated application-specific JWT claims."""

    model_config = ConfigDict(extra="ignore", strict=True)
    sub: str
    sid: str
    jti: str
    permissions: list[str]


class JWTSigner:
    """Keep the RSA private key exclusively inside auth-service."""

    def __init__(self, settings: Settings) -> None:
        key = serialization.load_pem_private_key(
            Path(settings.private_key_path).read_bytes(),
            password=None,
        )
        if not isinstance(key, RSAPrivateKey):
            message = "An RSA private key is required"
            raise TypeError(message)
        self._key = key
        self._settings = settings
        public = key.public_key().public_bytes(
            serialization.Encoding.DER,
            serialization.PublicFormat.SubjectPublicKeyInfo,
        )
        self._kid = hashlib.sha256(public).hexdigest()[:16]

    def issue(self, principal: Principal, session_id: UUID) -> str:
        now = datetime.now(UTC)
        return jwt.encode(
            {
                "iss": self._settings.issuer,
                "aud": self._settings.audience,
                "sub": str(principal.id),
                "sid": str(session_id),
                "jti": str(uuid4()),
                "iat": now,
                "nbf": now,
                "exp": now + timedelta(minutes=5),
                "permissions": sorted(principal.permissions),
            },
            self._key,
            algorithm="RS256",
            headers={"kid": self._kid, "typ": "at+jwt"},
        )

    def decode(self, token: str) -> Claims:
        try:
            header = jwt.get_unverified_header(token)
            if header.get("typ") != "at+jwt" or header.get("kid") != self._kid:
                message = "Invalid access token"
                raise AuthenticationError(message)
            payload = jwt.decode(
                token,
                self._key.public_key(),
                algorithms=["RS256"],
                audience=self._settings.audience,
                issuer=self._settings.issuer,
                options={
                    "require": ["exp", "iat", "nbf", "iss", "aud", "sub", "jti", "sid"]
                },
            )
            return Claims.model_validate(payload)
        except (jwt.InvalidTokenError, ValueError) as error:
            message = "Invalid access token"
            raise AuthenticationError(message) from error

    def jwks(self) -> dict[str, object]:
        numbers = self._key.public_key().public_numbers()
        public = {
            "kty": "RSA",
            "kid": self._kid,
            "use": "sig",
            "alg": "RS256",
            "n": _encode_integer(numbers.n),
            "e": _encode_integer(numbers.e),
        }
        return {"keys": [public]}


def _encode_integer(value: int) -> str:
    raw = value.to_bytes((value.bit_length() + 7) // 8, "big")
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")
