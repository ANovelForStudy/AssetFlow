# AssetFlow application chart

Auth API, asset API, RabbitMQ workers and the frontend/Nginx gateway. Install as `assetflow` after the platform release is ready. All external services resolve through stable names in the same namespace.

Pre-install/pre-upgrade Jobs run auth and asset migrations. Asset API Pods therefore override the Docker image's migration entrypoint and start Uvicorn directly. Failed hooks stop deployment; inspect their Job logs. Rollback does not downgrade database schemas.

Set a unique image tag for each update, import it into Minikube, then upgrade. The optional Ingress requires a separately installed controller and matching browser/OAuth configuration. Default access is loopback port-forwarding.

See [the deployment guide](../../../docs/kubernetes.md) for commands, replica changes, migrations, rollback and limitations.
