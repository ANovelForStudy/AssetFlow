"""GitHub OAuth and Google OIDC protocol adapter."""

import asyncio
import hmac

import httpx
import jwt
from pydantic import TypeAdapter

from src.contexts.identity.application.errors import AuthenticationError
from src.contexts.identity.application.federation import FederatedIdentity
from src.infrastructure.federation.configuration import Provider
from src.infrastructure.federation.schemas import (
    GithubEmail,
    GithubUser,
    GoogleIdentity,
    ProviderToken,
    Transaction,
)

google_keys = jwt.PyJWKClient("https://www.googleapis.com/oauth2/v3/certs", timeout=5)


def _google_identity(token: str, provider: Provider, nonce: str) -> FederatedIdentity:
    key = google_keys.get_signing_key_from_jwt(token)
    payload = jwt.decode(
        token,
        key.key,
        algorithms=["RS256"],
        audience=provider.client_id,
        issuer=["https://accounts.google.com", "accounts.google.com"],
        options={"require": ["exp", "iat", "iss", "aud", "sub", "nonce"]},
    )
    identity = GoogleIdentity.model_validate(payload)
    if not identity.email_verified or not hmac.compare_digest(identity.nonce, nonce):
        message = "Unverified Google identity"
        raise AuthenticationError(message)
    return FederatedIdentity("google", identity.sub, str(identity.email))


async def exchange(
    provider: Provider, code: str, redirect_uri: str, transaction: Transaction
) -> FederatedIdentity:
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.post(
            provider.token_url,
            data={
                "client_id": provider.client_id,
                "client_secret": provider.client_secret,
                "code": code,
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code",
                "code_verifier": transaction.verifier,
            },
            headers={"Accept": "application/json"},
        )
        response.raise_for_status()
        token = ProviderToken.model_validate_json(response.content)
        if provider.name == "google":
            if token.id_token is None:
                message = "Missing Google identity token"
                raise AuthenticationError(message)
            return await asyncio.to_thread(
                _google_identity, token.id_token, provider, transaction.nonce
            )
        headers = {
            "Authorization": f"Bearer {token.access_token}",
            "Accept": "application/vnd.github+json",
        }
        user_response = await client.get("https://api.github.com/user", headers=headers)
        user_response.raise_for_status()
        user = GithubUser.model_validate_json(user_response.content)
        email_response = await client.get(
            "https://api.github.com/user/emails", headers=headers
        )
        email_response.raise_for_status()
        emails = TypeAdapter(list[GithubEmail]).validate_json(email_response.content)
        for email in emails:
            if email.primary and email.verified:
                return FederatedIdentity("github", str(user.id), str(email.email))
        message = "A verified primary email is required"
        raise AuthenticationError(message)
