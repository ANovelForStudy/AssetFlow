"""Exercise team collaboration through the deployed same-origin gateway."""

import time

import httpx

from smoke import ORIGIN, authenticate


def create_workspace(client: httpx.Client) -> tuple[str, str]:
    response = client.post("/api/assets/workspaces", json={"name": "Collaboration smoke"})
    response.raise_for_status()
    workspace = str(response.json()["id"])
    response = client.post(
        f"/api/assets/workspaces/{workspace}/collections", json={"name": "Shared files"}
    )
    response.raise_for_status()
    return workspace, str(response.json()["id"])


def invite(owner: httpx.Client, guest: httpx.Client, workspace: str, role: str) -> None:
    response = owner.post(
        f"/api/assets/workspaces/{workspace}/invitations", json={"role": role}
    )
    response.raise_for_status()
    body = {"token": response.json()["token"]}
    guest.post("/api/assets/invitations/accept", json=body).raise_for_status()
    assert guest.post("/api/assets/invitations/accept", json=body).status_code == 400


def check_revocation(client: httpx.Client, asset_id: str, collection: str) -> None:
    for suffix in ("", "/content", "/metadata", "/permissions"):
        assert client.get(f"/api/assets/{asset_id}{suffix}").status_code == 403
    assert (
        client.get(
            f"/api/assets/{asset_id}/content", params={"preview": "true"}
        ).status_code
        == 403
    )
    assert client.delete(f"/api/assets/{asset_id}").status_code == 403
    assert (
        client.get(
            f"/api/assets/collections/{collection}/assets", params={"query": "team"}
        ).status_code
        == 403
    )


def main() -> None:
    with (
        httpx.Client(base_url=ORIGIN, headers={"Origin": ORIGIN}, timeout=30) as owner,
        httpx.Client(base_url=ORIGIN, headers={"Origin": ORIGIN}, timeout=30) as editor,
        httpx.Client(base_url=ORIGIN, headers={"Origin": ORIGIN}, timeout=30) as viewer,
    ):
        for client in (owner, editor, viewer):
            authenticate(client)
        workspace, collection = create_workspace(owner)
        assert (
            editor.get(f"/api/assets/workspaces/{workspace}/collections").status_code
            == 403
        )
        invite(owner, editor, workspace, "editor")
        invite(owner, viewer, workspace, "viewer")
        original = b"Team collection smoke test\n"
        response = editor.post(
            "/api/assets",
            params={"filename": "team-smoke.txt", "collection_id": collection},
            headers={"Content-Type": "text/plain"},
            content=original,
        )
        response.raise_for_status()
        identifier = str(response.json()["id"])
        assert viewer.get(f"/api/assets/{identifier}/content").content == original
        assert viewer.delete(f"/api/assets/{identifier}").status_code == 403
        assert (
            viewer.post(
                "/api/assets",
                params={"filename": "denied.txt", "collection_id": collection},
                headers={"Content-Type": "text/plain"},
                content=original,
            ).status_code
            == 403
        )
        assert (
            viewer.post(
                f"/api/assets/workspaces/{workspace}/invitations", json={"role": "admin"}
            ).status_code
            == 403
        )
        assert viewer.get(f"/api/assets/{identifier}/permissions").json() == [
            "assets:read"
        ]
        for _ in range(30):
            response = viewer.get(
                f"/api/assets/collections/{collection}/assets", params={"query": "team"}
            )
            response.raise_for_status()
            if any(asset["id"] == identifier for asset in response.json()):
                break
            time.sleep(1)
        else:
            raise AssertionError("Collection search projection did not catch up")
        assert not any(
            asset["id"] == identifier for asset in editor.get("/api/assets").json()
        )
        user_id = editor.get("/api/auth/session/me").json()["id"]
        owner.put(
            f"/api/assets/workspaces/{workspace}/members/{user_id}", json={"role": None}
        ).raise_for_status()

        check_revocation(editor, identifier, collection)

        assert owner.get(f"/api/assets/{identifier}/content").content == original
        owner.delete(f"/api/assets/{identifier}").raise_for_status()
        print(
            "Collaboration smoke passed: invitations, scoped roles, search and revocation"
        )


if __name__ == "__main__":
    main()
