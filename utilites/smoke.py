"""Exercise a local Compose or Kubernetes gateway without exposing credentials."""

import base64
import hashlib
import secrets
import time
from urllib.parse import parse_qs, urlparse

import httpx

ORIGIN = "http://localhost:8080"


def authenticate(client: httpx.Client) -> tuple[str, str]:
    suffix = secrets.token_hex(6)
    password = secrets.token_urlsafe(24)
    csrf = client.get("/api/auth/session/csrf").json()["csrf_token"]
    client.headers.update({"X-CSRF-Token": csrf})
    response = client.post(
        "/api/auth/session/register",
        json={
            "email": f"smoke-{suffix}@example.com",
            "username": f"smoke_{suffix}",
            "password": password,
        },
    )
    response.raise_for_status()
    client.post(
        "/api/auth/session/login",
        json={"email": f"smoke-{suffix}@example.com", "password": password},
    ).raise_for_status()
    verifier = secrets.token_urlsafe(48)
    challenge = (
        base64
        .urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
        .rstrip(b"=")
        .decode()
    )
    state = secrets.token_urlsafe(24)
    redirect = ORIGIN + "/callback"
    response = client.get(
        "/api/auth/oauth/authorize",
        params={
            "client_id": "assetflow-web",
            "redirect_uri": redirect,
            "code_challenge": challenge,
            "state": state,
        },
    )
    assert response.status_code == 302, response.text
    query = parse_qs(urlparse(response.headers["location"]).query)
    assert query["state"] == [state]
    form = {
        "grant_type": "authorization_code",
        "client_id": "assetflow-web",
        "redirect_uri": redirect,
        "code": query["code"][0],
        "code_verifier": verifier,
    }
    response = client.post("/api/auth/oauth/token", data=form)
    response.raise_for_status()
    token = response.json()["access_token"]
    assert client.post("/api/auth/oauth/token", data=form).status_code == 400
    client.headers["Authorization"] = f"Bearer {token}"
    return token, client.cookies.get("af_refresh") or ""


def main() -> None:
    with httpx.Client(base_url=ORIGIN, headers={"Origin": ORIGIN}, timeout=30) as client:
        _, previous_refresh = authenticate(client)
        assert client.get("/api/auth/session/me").status_code == 200
        assert client.get("/api/auth/users").status_code == 403
        original = b"AssetFlow integration smoke test\n"
        response = client.post(
            "/api/assets",
            params={"filename": "smoke.txt"},
            content=original,
            headers={"Content-Type": "text/plain"},
        )
        response.raise_for_status()
        asset_id = response.json()["id"]
        for _ in range(30):
            asset = client.get(f"/api/assets/{asset_id}").json()
            if asset["status"] in {"ready", "failed"}:
                break
            time.sleep(1)
        assert asset["status"] == "ready", asset
        for _ in range(30):
            metadata = client.get(f"/api/assets/{asset_id}/metadata")
            metadata.raise_for_status()
            if metadata.json() is not None:
                break
            time.sleep(1)
        analysis = metadata.json()
        assert analysis is not None, "Metadata projection never completed"
        assert analysis["sha256"] == hashlib.sha256(original).hexdigest()
        assert analysis["size_bytes"] == len(original)
        assert analysis["text"]["lines"] == 1
        assert client.get(f"/api/assets/{asset_id}/content").content == original
        preview = client.get(
            f"/api/assets/{asset_id}/content", params={"preview": "true"}
        )
        assert preview.status_code == 200
        assert preview.headers["content-type"].startswith("image/webp")
        with httpx.Client(
            base_url=ORIGIN, headers={"Origin": ORIGIN}, timeout=30
        ) as other:
            authenticate(other)
            response = other.get(f"/api/assets/{asset_id}")
            assert response.status_code == 403, (
                f"Expected ownership rejection (403), got {response.status_code}"
            )
            assert other.get(f"/api/assets/{asset_id}/metadata").status_code == 403
            assert other.delete(f"/api/assets/{asset_id}").status_code == 403
            matches = other.get("/api/assets", params={"query": "smoke"})
            matches.raise_for_status()
            assert not matches.json()
        for _ in range(30):
            matches = client.get("/api/assets", params={"query": "smo"})
            matches.raise_for_status()
            if any(item["id"] == asset_id for item in matches.json()):
                break
            time.sleep(1)
        else:
            raise AssertionError("Uploaded asset never appeared in search")
        assert client.delete(f"/api/assets/{asset_id}").status_code == 204
        assert client.get(f"/api/assets/{asset_id}").status_code == 404
        assert client.get(f"/api/assets/{asset_id}/metadata").status_code == 404
        assert client.get(f"/api/assets/{asset_id}/content").status_code == 404
        assert not client.get("/api/assets", params={"query": "smoke"}).json()
        client.post(f"/api/assets/{asset_id}/restore").raise_for_status()
        assert client.get(f"/api/assets/{asset_id}/content").content == original
        assert client.delete(f"/api/assets/{asset_id}").status_code == 204
        response = client.post(
            "/api/auth/oauth/token",
            data={"grant_type": "refresh_token", "client_id": "assetflow-web"},
        )
        response.raise_for_status()
        fresh_access = response.json()["access_token"]
        client.cookies.clear()
        client.cookies.set("af_refresh", previous_refresh)
        client.cookies.set("af_csrf", client.headers["X-CSRF-Token"])
        assert (
            client.post(
                "/api/auth/oauth/token",
                data={"grant_type": "refresh_token", "client_id": "assetflow-web"},
            ).status_code
            == 400
        )
        assert (
            client.get(
                "/api/auth/session/me",
                headers={"Authorization": f"Bearer {fresh_access}"},
            ).status_code
            == 401
        )
    print(
        "PASS: registration, PKCE, code replay, RBAC, upload, processing, "
        "MongoDB metadata, download, ownership, search, deletion, refresh reuse"
    )


if __name__ == "__main__":
    main()
