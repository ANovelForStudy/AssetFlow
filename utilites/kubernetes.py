"""Prepare local Kubernetes secrets and load Docker images into Minikube."""

import argparse
import json
import shutil
import subprocess  # ruff: ignore[suspicious-subprocess-import] -- Local CLI orchestration requires subprocesses.
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTEXT = "assetflow"
NAMESPACE = "assetflow"


def executable(name: str) -> str:
    """Resolve a required CLI once per invocation through the user's tool PATH."""
    path = shutil.which(name)
    if path is None:
        raise FileNotFoundError(name)
    return path


def execute(arguments: list[str], *, capture: bool = False) -> str:
    """Run a command without a shell and fail immediately on an error."""
    result = subprocess.run(  # ruff: ignore[subprocess-without-shell-equals-true] -- Fixed CLI commands, argument lists, no shell.
        [executable(arguments[0]), *arguments[1:]],
        cwd=ROOT,
        check=True,
        text=True,
        capture_output=capture,
    )
    return result.stdout if capture else ""


def apply(kind: str, name: str, values: dict[str, str] | None = None) -> None:
    """Send a resource on stdin so secret values never appear in command arguments."""
    resource: dict[str, object] = {
        "apiVersion": "v1",
        "kind": kind,
        "metadata": {"name": name},
    }
    if values is not None:
        resource["type"] = "Opaque"
        resource["stringData"] = values
    subprocess.run(  # ruff: ignore[subprocess-without-shell-equals-true] -- Manifest goes on stdin, not into a shell command.
        [
            executable("kubectl"),
            "--context",
            CONTEXT,
            "-n",
            NAMESPACE,
            "apply",
            "--server-side",
            "--field-manager=assetflow-local",
            "-f",
            "-",
        ],
        cwd=ROOT,
        check=True,
        text=True,
        input=json.dumps(resource),
        stdout=subprocess.DEVNULL,
    )


def prepare() -> None:
    """Reuse local credentials in separate Kubernetes databases without logging them."""
    configuration = json.loads(
        execute(
            [
                "docker",
                "compose",
                "-f",
                "infrastructure/compose/compose.yaml",
                "config",
                "--format",
                "json",
            ],
            capture=True,
        )
    )
    settings = dict(
        line.split("=", 1)
        for line in (ROOT / "infrastructure/compose/.env").read_text().splitlines()
        if "=" in line and not line.startswith("#")
    )
    apply("Namespace", NAMESPACE)
    platform_names = {
        "AUTH_DB_PASSWORD",
        "ASSET_DB_PASSWORD",
        "RABBITMQ_PASSWORD",
        "VALKEY_PASSWORD",
        "S3_SECRET_KEY",
        "WEED_ADMIN_UI_PASSWORD",
        "MONGO_ROOT_PASSWORD",
        "MONGO_ASSET_PASSWORD",
        "ELASTIC_PASSWORD",
        "KIBANA_SYSTEM_PASSWORD",
        "KIBANA_ENCRYPTION_KEY",
        "GRAFANA_ADMIN_PASSWORD",
    }
    apply(
        "Secret",
        "assetflow-platform",
        {key: value for key, value in settings.items() if key in platform_names},
    )
    for name in ("auth-service", "asset-service", "worker-service"):
        values = configuration["services"][name]["environment"]
        apply("Secret", f"assetflow-{name}", values)
    apply("Secret", "assetflow-jwt", {"jwt.pem": (ROOT / ".local/jwt.pem").read_text()})
    print("Prepared namespace and secrets; no credentials printed.")


def images(tag: str, *, build: bool) -> None:
    """Load versioned application images and cached upstream images into Minikube."""
    if build:
        execute([
            "docker",
            "compose",
            "-f",
            "infrastructure/compose/compose.yaml",
            "build",
            "auth-service",
            "asset-service",
            "worker-service",
            "gateway",
        ])
    for name in ("auth-service", "asset-service", "worker-service", "gateway"):
        image = f"assetflow-{name}:{tag}"
        print(f"Loading {image}", flush=True)
        execute(["docker", "tag", f"assetflow-{name}:latest", image])
        execute(["minikube", "-p", CONTEXT, "image", "load", image])
    configuration = json.loads(
        execute(
            [
                "docker",
                "compose",
                "-f",
                "infrastructure/compose/compose.yaml",
                "config",
                "--format",
                "json",
            ],
            capture=True,
        )
    )
    for service in configuration["services"].values():
        if "image" in service and "build" not in service:
            image = str(service["image"])
            print(f"Loading {image}", flush=True)
            execute(["minikube", "-p", CONTEXT, "image", "load", image])


def sync() -> None:
    """Bundle canonical infrastructure configs into self-contained Helm charts."""
    sources = {
        "infrastructure/valkey/valkey.conf": "valkey.conf",
        "infrastructure/mongo/init.js": "mongo.js",
        "infrastructure/otel/collector.yaml": "collector.yaml",
        "infrastructure/jaeger/config.yaml": "jaeger.yaml",
        "infrastructure/prometheus/prometheus.yaml": "prometheus.yaml",
        "infrastructure/grafana/provisioning/datasources/sources.yaml": "sources.yaml",
        "infrastructure/grafana/provisioning/dashboards/default.yaml": "dashboards.yaml",
        "infrastructure/grafana/dashboards/assetflow.json": "assetflow.json",
        "utilites/elastic.py": "elastic.py",
    }
    for source, target in sources.items():
        shutil.copyfile(
            ROOT / source, ROOT / "infrastructure/helm/platform/files" / target
        )
    nginx = (ROOT / "infrastructure/nginx/default.conf").read_text()
    nginx = nginx.replace("resolver 127.0.0.11 valid=10s ipv6=off;", "")
    nginx = nginx.replace(":8000 resolve;", ":8000;")
    (ROOT / "infrastructure/helm/applications/files/nginx.conf").write_text(nginx)


def main() -> None:
    """Select a non-destructive preparation operation for the dedicated local profile."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "images", "sync"))
    parser.add_argument("--tag", default="k8s-local")
    parser.add_argument("--build", action="store_true")
    args = parser.parse_args()
    if args.action == "prepare":
        prepare()
    elif args.action == "sync":
        sync()
    else:
        images(args.tag, build=args.build)


if __name__ == "__main__":
    main()
