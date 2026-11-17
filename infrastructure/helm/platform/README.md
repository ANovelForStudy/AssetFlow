# AssetFlow platform chart

Local single-node infrastructure with independent PVCs, explicit image tags and private ClusterIP Services. Install as `assetflow-platform` in namespace `assetflow` after preparing the external Secrets. Kibana is optional and disabled by default for memory efficiency.

See [the deployment guide](../../../docs/kubernetes.md) for setup, credentials, storage lifecycle, diagnostics and limitations. `values.yaml` is the configuration reference. Do not scale the stateful components: these PVCs are intended for one replica each.

Shared configuration files are bundled under `files/`. Refresh them with `uv run --project auth-service python utilites/kubernetes.py sync`, then commit both canonical configs and chart copies. Secret resources are deliberately outside Helm so credentials do not enter release values/history. Secrets must already exist before installation.
