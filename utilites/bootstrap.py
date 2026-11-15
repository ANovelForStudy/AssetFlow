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
    if not env.exists():
        values = {
            name: secrets.token_urlsafe(32)
            for name in (
                "AUTH_DB_PASSWORD",
                "ASSET_DB_PASSWORD",
                "RABBITMQ_PASSWORD",
                "VALKEY_PASSWORD",
                "S3_SECRET_KEY",
                "WORKER_TOKEN",
            )
        }
        with env.open("x", encoding="utf-8") as target:
            target.write(
                "\n".join(f"{name}={value}" for name, value in values.items()) + "\n"
            )


if __name__ == "__main__":
    main()
