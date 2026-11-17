# AssetFlow on local Kubernetes

This is a single-node **development deployment**, not a production or highly available cluster. The application contracts, database ownership, outboxes and telemetry remain the same as in Compose. [Russian walkthrough](kubernetes.ru.md).

## Deployment layout

```mermaid
flowchart LR
    Browser -->|localhost:8080, port-forward| Gateway
    subgraph Minikube profile assetflow
        subgraph Namespace assetflow
            Gateway --> Auth[auth-service Deployment]
            Gateway --> Asset[asset-service Deployment]
            Auth --> AuthDB[(auth-db StatefulSet + PVC)]
            Auth --> Valkey
            Asset --> AssetDB[(asset-db StatefulSet + PVC)]
            Asset --> RabbitMQ
            RabbitMQ --> Worker[worker-service Deployment]
            Worker --> Asset
            Asset --> SeaweedFS
            Worker --> SeaweedFS
            Asset --> MongoDB
            Asset --> Elasticsearch
            Auth --> Collector
            Asset --> Collector
            Worker --> Collector
            Collector --> Jaeger
            Prometheus --> Collector
            Grafana --> Prometheus
        end
    end
```

Two Helm releases share the namespace:

| Release | Chart | Responsibility |
| --- | --- | --- |
| `assetflow-platform` | `infrastructure/helm/platform` | Databases, RabbitMQ, Valkey, SeaweedFS, Elasticsearch, MongoDB, Collector, Jaeger, Prometheus, Grafana; optional Kibana |
| `assetflow` | `infrastructure/helm/applications` | Auth, asset API, worker, static frontend/Nginx gateway, migration hooks, optional Ingress |

The local chart uses fixed service/secret names. Keep these release names and use one installation per namespace. The helper deliberately selects context `assetflow` on every Kubernetes operation; it does not depend on your current context. Your previous `minikube` profile is independent.

### Kubernetes vocabulary

| Object | Meaning in this repository |
| --- | --- |
| Node | The Linux machine/container on which Pods run. This profile has one node. |
| Pod | A replaceable instance of a running service. Containers in a Pod share networking and volumes. Do not edit code inside Pods. |
| Deployment | Desired number and version of stateless Pods. Recreates failed Pods and rolls out new application images. |
| StatefulSet | Stable Pod identity and ordered replacement for local stateful components. It does not automatically configure database replication. |
| Service | Stable internal DNS name and virtual IP selecting ready Pods. `auth-service:8000` remains valid when the auth Pod changes. |
| Namespace | A grouping and naming boundary. It is not automatically a network/security boundary. |
| ConfigMap | Non-secret configuration files, mounted into containers. |
| Secret | Credentials and the JWT private key. Base64 is not encryption; restrict access to the cluster and backups. |
| PVC / PV | A storage request / the actual volume fulfilling it. Here Minikube provisions local storage. |
| Job | A finite task. Auth and asset database migrations must finish before application rollout. |
| Helm chart | Templates plus default values that produce Kubernetes manifests. |
| Helm release | An installed instance of a chart with revision history. |
| Ingress | HTTP routing rules interpreted by a separately installed controller. An Ingress YAML alone does not start a proxy. |

## Requirements and first launch

Run from the repository root in PowerShell. Docker Desktop must use Linux containers. Required commands: `docker`, `minikube`, `kubectl`, `uv`, `helm`. This deployment was prepared with Minikube 1.38.1, Kubernetes 1.35.1 and Helm 4.3.2.

The helper starts a Docker-driver profile with 4 CPUs and 6 GiB of memory. Docker Desktop needs at least 8 GiB available. Stop the Compose stack before using the same host ports and memory:

```powershell
docker compose -f infrastructure/compose/compose.yaml stop
pwsh -File utilites/minikube.ps1 start
pwsh -File utilites/minikube.ps1 prepare
pwsh -File utilites/minikube.ps1 images -Build
pwsh -File utilites/minikube.ps1 deploy
pwsh -File utilites/minikube.ps1 status
```

`images -Build` builds all four application images with the existing Dockerfiles, tags them `k8s-local` and imports them and the upstream images into Minikube. With already current Docker images, omit `-Build`. The first import is substantial; subsequent imports reuse cached layers. If an upstream image is not cached in Docker, pull its exact tag from `infrastructure/compose/compose.yaml` before retrying. No public image registry is required for application images.

Helm can be installed from its [official installation instructions](https://helm.sh/docs/intro/install/). The helper also detects a repository-local binary at `.local/tools/windows-amd64/helm.exe`. The initial setup downloaded Helm 4.3.2 from `get.helm.sh` and checked its SHA-256 before extraction. This ignored binary is not committed; another developer must install Helm themselves.

`prepare` runs the existing bootstrap and submits secrets directly on stdin. Passwords do not enter command-line arguments, rendered Helm manifests or Helm release values. It reuses the existing ignored Compose `.env` and `.local/jwt.pem`, but **Kubernetes data is separate**: Compose users, files and traces are not copied. For independently rotated environments, provision independent secrets instead of this local convenience helper. Existing database passwords cannot be rotated merely by changing their Secret.

`deploy` installs/updates the platform and waits for readiness, then installs/updates the application release. Migration Jobs are Helm `pre-install,pre-upgrade` hooks. They run once per deployment, not once per replica. A failed migration prevents that application release from proceeding. Completed migration Jobs remain available for logs until the next deployment replaces them.

Kibana is defined but disabled by default to fit the 6 GiB profile. Elasticsearch itself is enabled and search works. Enable Kibana after increasing available memory, as described below.

## Open the application and administration interfaces

Run this in a terminal and leave it running:

```powershell
pwsh -File utilites/minikube.ps1 forward
```

Open <http://localhost:8080>. Ctrl+C stops only the tunnel, not the application. Port-forward selects a Pod; after that Pod is replaced, restart the tunnel. If you see an old login session from Compose, sign out or clear the site's cookies.

For monitoring, use three additional terminals:

```powershell
pwsh -File utilites/minikube.ps1 forward -Service grafana -Port 3000
pwsh -File utilites/minikube.ps1 forward -Service prometheus -Port 9090
pwsh -File utilites/minikube.ps1 forward -Service jaeger -Port 16686
```

Other optional tunnels:

```powershell
pwsh -File utilites/minikube.ps1 forward -Service rabbitmq -Port 15672
pwsh -File utilites/minikube.ps1 forward -Service object-storage -Port 12535
pwsh -File utilites/minikube.ps1 forward -Service kibana -Port 5601
```

Only run the Kibana tunnel if Kibana is enabled and ready. All tunnels bind to loopback. The browser links in Grafana assume Jaeger is forwarded to localhost:16686. Grafana credentials remain `admin` / the local `GRAFANA_ADMIN_PASSWORD`; see [observability](observability.md) for the trace walkthrough.

Create explicit test accounts, without editing PostgreSQL:

```powershell
kubectl --context assetflow -n assetflow exec -it deployment/auth-service -- python -m src.setup.bootstrap --demo-prefix demo
```

The command prompts for a password and creates `demo.viewer@example.com`, `demo.member@example.com`, `demo.admin@example.com`. It refuses to overwrite existing identities. Use a new prefix for another set. For one administrator, use `--admin-email you@example.com` instead.

## Verify the deployment

With gateway, Grafana, Prometheus and Jaeger port-forwards running:

```powershell
uv run --project auth-service python utilites/smoke.py
uv run --project auth-service python utilites/observability.py
```

The first exercises real authentication, upload, worker processing, MongoDB projection, search, download and deletion. The second checks four scrape targets, metrics, the three-service processing trace and Grafana. Smoke accounts remain in the local database; its test asset is deleted. Both tools target localhost, so keep Compose stopped to ensure they reach Kubernetes.

## Inspect and diagnose

```powershell
kubectl --context assetflow -n assetflow get pods,svc,pvc,jobs
kubectl --context assetflow -n assetflow get events --sort-by=.lastTimestamp
kubectl --context assetflow -n assetflow describe pod <pod-name>
kubectl --context assetflow -n assetflow logs deployment/asset-service --tail=100
kubectl --context assetflow -n assetflow logs -l app.kubernetes.io/name=worker-service --prefix --tail=100
kubectl --context assetflow -n assetflow logs <pod-name> --previous
kubectl --context assetflow -n assetflow logs job/auth-service-migrate
kubectl --context assetflow -n assetflow logs job/asset-service-migrate
kubectl --context assetflow -n assetflow get endpointslices
```

`get` summarizes; `describe` gives scheduling/probe/volume details; `logs --previous` reads the previous crashed container. Read events before restarting things blindly.

| Symptom | First checks |
| --- | --- |
| `Pending` | `describe pod`: insufficient memory/CPU or an unbound PVC; inspect `get pvc` and default StorageClass. |
| `ImagePullBackOff` | Correct image tag? Imported into profile `assetflow`? `minikube -p assetflow image ls`. Local application images use `IfNotPresent`. |
| `CrashLoopBackOff` | Current/previous logs, missing Secrets, dependency connections, migrations, file permissions. |
| `OOMKilled` | Container exceeded memory limit; inspect `describe`, reduce concurrency or increase the limit and cluster capacity. |
| Pod running, not ready | Readiness probe fails; check logs and whether the application actually accepts requests. |
| Gateway 502 | Auth/asset Service has no ready endpoints, or backend startup failed. |
| `localhost` refuses connection | Port-forward terminal stopped, selected Pod replaced, or another process owns the local port. |
| Worker starts again | Kubernetes restarts a failed process; verify idempotency/redelivery and asset outcome rather than assuming a second upload. |
| Helm failed | `helm status`, migration Job logs, events. Correct the cause and run upgrade again. |
| Fresh token unexpectedly returns 401 after host resume | Compare host/node time and logs. A backwards clock adjustment was observed during setup; one smoke run failed, two subsequent full runs passed. The cause was not conclusively established. Do not disable JWT time validation to hide it. |

Pods with `Completed` status for successful migration Jobs are expected. Some initial dependency retries are normal. Readiness is not proof that all external dependencies work: the smoke tests provide that broader verification. Workers have no fabricated HTTP health endpoint; process failures trigger restart, but detecting a hung consumer needs a future heartbeat/liveness design.

A killed Helm process can leave a release `pending-install` or `pending-upgrade`. First ensure no Helm operation is still running and inspect `helm history` and live resources. During this setup the interrupted initial platform install was recovered by `helm rollback assetflow-platform 1 --kube-context assetflow -n assetflow --wait --timeout 5m`, reapplying its stored revision without deleting PVCs. This is a recovery example for that specific first-install state, not a command to blindly run on every failed release. On upgrades select a known suitable revision and consider database compatibility.

## Daily development and updates

Source edits on Windows are **not** mounted into Pods. Rebuild, import and roll out a new image tag. Use a new tag for every code change; reusing a tag may leave Kubernetes with the old cached image and an unchanged Pod template.

```powershell
$tag = 'dev-' + (Get-Date -Format 'yyyyMMdd-HHmmss')
pwsh -File utilites/minikube.ps1 images -Build -Tag $tag
pwsh -File utilites/minikube.ps1 deploy -Tag $tag
kubectl --context assetflow -n assetflow rollout status deployment/asset-service
```

The wrapper updates both releases. To update only the applications, invoke Helm directly with the same four image overrides (or a small ignored values file). For a single-service change:

```powershell
helm upgrade assetflow infrastructure/helm/applications --kube-context assetflow -n assetflow --reuse-values --set-string components.worker-service.container.image=assetflow-worker-service:YOUR-NEW-TAG --wait --timeout 10m
```

Use the local Helm path instead of `helm` if it is not on PATH. This still executes migration hooks; migrations must remain safe and backward compatible. The chart bypasses asset-service's Compose startup migration script, because the separate Job owns migration execution.

After changing shared infrastructure configs, bundle them and commit both source and chart copies:

```powershell
uv run --project auth-service python utilites/kubernetes.py sync
helm lint --strict infrastructure/helm/platform infrastructure/helm/applications
```

Canonical configs remain under `infrastructure/otel`, `grafana`, `prometheus`, etc. Bundled chart `files/` make the charts self-contained. Config checksums trigger Pod replacement on upgrade, because subPath-mounted ConfigMaps do not live-update. Kubernetes Nginx uses stable Service IPs; the Docker-specific `127.0.0.11` resolver is removed during bundling. Replacing a Service itself may require restarting gateway; normal Pod rollouts do not change its IP.

Secret changes do not automatically restart Pods. Rerun `prepare`, then deliberately roll out the affected Deployments. Coordinate database credential rotation separately. Do not put passwords in `values.yaml`, `--set`, screenshots or Git.

## Scaling, release history and rollback

For a temporary experiment:

```powershell
kubectl --context assetflow -n assetflow scale deployment/worker-service --replicas=3
```

Helm owns the declared count: a later upgrade can restore it. For a lasting change, edit `components.worker-service.replicas` in application values and upgrade. Start with workers or auth; do not scale stateful components using this single-node chart. Database HA requires replication design, not just another Pod. Asset-service scaling should include dedicated concurrent-outbox tests before increasing its replica count.

```powershell
helm --kube-context assetflow -n assetflow list
helm --kube-context assetflow -n assetflow history assetflow
helm --kube-context assetflow -n assetflow rollback assetflow <revision> --wait --timeout 10m
```

Rollback restores Kubernetes release configuration, **not database schema or stored data**. Prefer additive migrations compatible with the previous application version; test recovery separately. No automatic database downgrade hook is installed.

## Storage and stopping

Each stateful component has its own PVC using the default Minikube StorageClass. PVCs have Helm's `resource-policy: keep` so release removal does not intentionally delete them. This is not a backup: profile deletion, disk failure or explicit PVC/PV deletion can still destroy data. Persistent workloads are single-replica and have no failover guarantee. Keep database and object-storage backups together when designing a recovery procedure.

Normal stop:

```powershell
pwsh -File utilites/minikube.ps1 stop
```

Normal resume:

```powershell
pwsh -File utilites/minikube.ps1 start
pwsh -File utilites/minikube.ps1 status
pwsh -File utilites/minikube.ps1 forward
```

Images, releases and data normally remain in the profile; do not reinstall or regenerate secrets on every start. `minikube delete`, namespace deletion, PVC deletion and Compose `down -v` are not normal stop commands. The helper has no deletion action.

To switch back to Compose, stop the profile and all port-forwards, then run `docker compose -f infrastructure/compose/compose.yaml up -d`. It uses its original independent data.

## Optional Kibana and Ingress

For Kibana, first give Docker/Minikube enough memory (8–10 GiB for the profile is a more comfortable starting point; actual usage depends on load). Set `components.kibana.enabled: true` in platform values and upgrade. Its init container provisions the Elasticsearch service user's password before Kibana starts. It uses the initial local auth image for the provisioning utility. Do not delete the `k8s-local` auth image while this configuration is in use.

The application chart includes an **optional** Ingress, disabled by default. Its default class is `traefik`; no ingress controller is installed by this deployment. Install/configure a controller first, then set `ingress.enabled`, `className` and `host`. On Windows with the Docker driver, a node IP may not be directly reachable; the controller also needs an appropriate tunnel/exposure. Start with port-forwarding before introducing that layer.

Changing the browser origin requires matching auth origin, issuer, redirect URI, provider callback registrations and any frontend client configuration. Current localhost:8080 preserves the working OAuth configuration. Enabling Ingress alone does not perform these changes or add TLS.

## Deliberate limits

No production HA, backup automation, TLS termination, NetworkPolicy enforcement, external secret manager, autoscaling, ingress controller, log storage or GitOps controller is included. Service-account tokens are not mounted into application Pods. Application containers run without root/capability escalation. Infrastructure images keep the initialization permissions they require. Monitoring UIs are internal ClusterIP Services and are exposed only by explicitly requested loopback port-forwards.

The next useful experiments are a worker restart during processing, resource measurements under load, reproducible restore, then ingress/TLS and CI image delivery. Keep the existing outbox/idempotency guarantees under test while doing them.

References: [Kubernetes concepts](https://kubernetes.io/docs/concepts/), [Minikube Docker driver](https://minikube.sigs.k8s.io/docs/drivers/docker/), [loading images](https://minikube.sigs.k8s.io/docs/handbook/pushing/), [Helm hooks](https://helm.sh/docs/topics/charts_hooks/).
