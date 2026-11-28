from datetime import UTC, datetime, timedelta
from uuid import uuid4

import allure
import pytest

from src.contexts.oauth.domain.entities import AuthorizationGrant
from src.contexts.oauth.domain.errors import InvalidGrantError, InvalidRedirectUriError
from src.contexts.oauth.domain.value_objects import (
    AccessTokenClaims,
    OAuthClientId,
    RedirectUri,
    Scope,
    TokenLifetime,
)

pytestmark = [
    allure.epic("Identity and Access"),
    allure.feature("OAuth and Token Lifecycle"),
]


def test_authorization_grant_is_bound_to_client_redirect_uri_and_single_use() -> None:
    now = datetime(2026, 1, 1, tzinfo=UTC)
    client_id = OAuthClientId(uuid4())
    redirect_uri = RedirectUri("https://app.example.test/oauth/callback")
    grant = AuthorizationGrant(
        client_id=client_id,
        subject="user-1",
        redirect_uri=redirect_uri,
        scopes=frozenset({Scope("assets.read")}),
        expires_at=now + timedelta(minutes=5),
    )

    redeemed = grant.redeem(now=now, client_id=client_id, redirect_uri=redirect_uri)

    assert redeemed.used
    with pytest.raises(InvalidGrantError):
        redeemed.redeem(now=now, client_id=client_id, redirect_uri=redirect_uri)


def test_access_token_claims_have_a_bounded_lifetime() -> None:
    now = datetime(2026, 1, 1, tzinfo=UTC)

    claims = AccessTokenClaims.issue(
        subject="user-1",
        audience="asset-service",
        scopes=frozenset({Scope("assets.read")}),
        permissions=frozenset({"assets:read"}),
        lifetime=TokenLifetime(timedelta(minutes=15)),
        now=now,
    )

    assert claims.issued_at == now
    assert claims.expires_at == now + timedelta(minutes=15)


def test_redirect_uri_rejects_insecure_non_loopback_uri() -> None:
    with pytest.raises(InvalidRedirectUriError):
        RedirectUri("http://app.example.test/oauth/callback")
