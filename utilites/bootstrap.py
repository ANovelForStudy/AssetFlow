"""Generate local deployment secrets without overwriting existing credentials."""

import secrets
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    local = root / ".local"
    local.mkdir(exist_ok=True)
    key = local / "jwt.pem"
    if not key.exists():
        private = rsa.generate_private_key(public_exponent=65_537, key_size=3_072)
        with key.open("xb") as target:
            target.write(
                private.private_bytes(
                    serialization.Encoding.PEM,
                    serialization.PrivateFormat.PKCS8,
                    serialization.NoEncryption(),
                )
            )
    env = root / "infrastructure" / "compose" / ".env"
    existing = env.read_text(encoding="utf-8") if env.exists() else ""
    names = {
        line.partition("=")[0].strip() for line in existing.splitlines() if "=" in line
    }
    values = {
        name: secrets.token_urlsafe(32)
        for name in (
            "AUTH_DB_PASSWORD",
            "ASSET_DB_PASSWORD",
            "RABBITMQ_PASSWORD",
            "VALKEY_PASSWORD",
            "S3_SECRET_KEY",
            "WORKER_TOKEN",
            "ELASTIC_PASSWORD",
            "WEED_ADMIN_UI_PASSWORD",
            "MONGO_ROOT_PASSWORD",
            "MONGO_ASSET_PASSWORD",
            "KIBANA_SYSTEM_PASSWORD",
            "KIBANA_ENCRYPTION_KEY",
            "GRAFANA_ADMIN_PASSWORD",
        )
        if name not in names
    }
    with env.open("a", encoding="utf-8") as target:
        target.write(
            ("\n" if existing and not existing.endswith("\n") else "")
            + "".join(f"{name}={value}\n" for name, value in values.items())
        )


if __name__ == "__main__":
    main()
