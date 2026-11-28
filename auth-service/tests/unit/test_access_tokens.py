"""Access tokens must be bound to their issuer, audience, purpose, and lifetime."""

from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import allure
import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from pydantic import SecretStr

from src.contexts.identity.application.contracts import Principal
from src.contexts.identity.application.errors import AuthenticationError
from src.infrastructure.security.jwt import JWTSigner
from src.setup.settings import Settings

pytestmark = [
    allure.epic("Identity and Access"),
    allure.feature("OAuth and Token Lifecycle"),
]


@pytest.fixture()
def signing(tmp_path: Path) -> tuple[JWTSigner, rsa.RSAPrivateKey]:
    key = rsa.generate_private_key(public_exponent=65_537, key_size=2_048)
    path = tmp_path / "signing.pem"
    path.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
    settings = Settings(
        database_url=SecretStr("postgresql://unused"),
        valkey_url=SecretStr("redis://unused"),
        private_key_path=str(path),
    )
    return JWTSigner(settings), key


def test_valid_access_token_identifies_its_user_and_session(
    signing: tuple[JWTSigner, rsa.RSAPrivateKey],
) -> None:
    signer, _ = signing
    principal = Principal(
        uuid4(), "user@example.com", "user", frozenset({"assets:read"}), ("viewer",)
    )
    session_id = uuid4()

    claims = signer.decode(signer.issue(principal, session_id))

    assert claims.sub == str(principal.id)
    assert claims.sid == str(session_id)
    assert claims.permissions == ["assets:read"]


@pytest.mark.parametrize("invalid_claim", ("iss", "aud", "exp", "missing_exp", "typ"))
def test_invalid_access_token_is_rejected(
    signing: tuple[JWTSigner, rsa.RSAPrivateKey],
    invalid_claim: str,
) -> None:
    signer, key = signing
    principal = Principal(uuid4(), "user@example.com", "user", frozenset(), ())
    valid = signer.issue(principal, uuid4())
    payload = jwt.decode(
        valid,
        key.public_key(),
        algorithms=["RS256"],
        audience="assetflow",
        issuer="http://localhost:8080/api/auth",
    )
    headers = jwt.get_unverified_header(valid)
    if invalid_claim == "missing_exp":
        payload.pop("exp")
    elif invalid_claim == "typ":
        headers["typ"] = "JWT"
    elif invalid_claim == "exp":
        payload["exp"] = datetime.now(UTC) - timedelta(seconds=1)
    else:
        payload[invalid_claim] = "untrusted"
    invalid = jwt.encode(payload, key, algorithm="RS256", headers=headers)

    with pytest.raises(AuthenticationError):
        signer.decode(invalid)
