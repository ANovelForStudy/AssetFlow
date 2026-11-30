# Engineering case studies

These two decisions sit on the same product workflow. A team shares files in a
workspace, and workspace owners can review how those files and permissions
changed.

## Keeping shared assets inside their workspace

An editor can upload a file to a shared collection and later leave the team.
The collection still needs that file, and the former editor's personal library
must never expose it. Search also needs to respect the same boundary while its
index catches up with recent changes.

The asset service stores the collection binding and current workspace membership
in PostgreSQL. Collection access uses the caller's current membership. Personal
queries exclude collection-bound assets. Searches within a collection rank
eligible IDs in Elasticsearch and recheck collection membership of the returned
assets in PostgreSQL before responding.

The current implementation bounds the candidate set passed to Elasticsearch.
Projecting collection IDs into the index would support larger sets while
keeping live access checks in PostgreSQL.

[Collaboration design](collaboration.md) ·
[PostgreSQL access tests](../asset-service/tests/integration/test_collaboration.py)

## Recording an action and its history together

Workspace owners need to know who moved a file to trash, restored it, or
changed someone's role. The history also needs to match what actually committed.

The asset service stages the workspace activity entry in the same PostgreSQL
session as the change. An upload commits the asset, the activity entry, and the
processing intent together. The journal stores the actor and resource snapshot
so the entry can still be understood after a member or asset is removed.
Reading the journal requires `audit:read` in the current workspace.

The integration tests deliberately fail an upload after flushing its pending
writes. A fresh session sees neither the asset nor a corresponding history
entry. Separate tests check that workspace members cannot read another
workspace's history or reuse one of its pagination cursors.

[Activity design and API](collaboration.md#workspace-activity) ·
[PostgreSQL transaction tests](../asset-service/tests/integration/test_activity.py)


## Record the product demo

Run the application on port 8080, install the frontend dependencies and the
Playwright Chromium headless shell, and make FFmpeg available on PATH.
Run the command from the repository root.

```powershell
node utilites/record-demo.mjs
```

The recorder creates separate local editor and owner accounts and a demo
workspace. It uses generated artwork and records only the collection,
asset details, search, and activity views. The clips and assembled MP4 are
written to `.local/demo`. Pass another directory as the first argument to
keep multiple takes. With existing clips, `--export <directory>` rebuilds the
MP4 without opening a browser.
