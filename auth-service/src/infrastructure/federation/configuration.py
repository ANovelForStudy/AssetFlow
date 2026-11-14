"""Fixed provider endpoints; clients cannot supply arbitrary issuer URLs."""

from dataclasses import dataclass

from src.setup.settings import Settings


@dataclass(frozen=True, slots=True)
class Provider:
    name: str
    client_id: str
    client_secret: str
    authorization_url: str
    token_url: str
    scope: str


def providers(settings: Settings) -> dict[str, Provider]:
    candidates = (
        Provider(
            "github",
            settings.github_client_id,
            settings.github_client_secret.get_secret_value(),
            "https://github.com/login/oauth/authorize",
            "https://github.com/login/oauth/access_token",
            "read:user user:email",
        ),
        Provider(
            "google",
            settings.google_client_id,
            settings.google_client_secret.get_secret_value(),
            "https://accounts.google.com/o/oauth2/v2/auth",
            "https://oauth2.googleapis.com/token",
            "openid email profile",
        ),
    )
    return {
        provider.name: provider
        for provider in candidates
        if provider.client_id and provider.client_secret
    }
