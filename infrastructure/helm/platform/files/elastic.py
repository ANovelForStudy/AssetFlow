"""Provision Kibana's server identity without exposing Elasticsearch credentials."""

import os

import httpx


def main() -> None:
    """Update the built-in service user's password before Kibana starts."""
    with httpx.Client(
        base_url="http://elasticsearch:9200",
        auth=("elastic", os.environ["ELASTIC_PASSWORD"]),
        timeout=30,
    ) as client:
        response = client.post(
            "/_security/user/kibana_system/_password",
            json={"password": os.environ["KIBANA_SYSTEM_PASSWORD"]},
        )
        response.raise_for_status()


if __name__ == "__main__":
    main()
