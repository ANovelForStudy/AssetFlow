# GitLab CI and local deployment

GitHub hosts the portfolio repository. Push the same `develop` commits to the
`gitlab` remote to run the [GitLab pipeline](https://gitlab.com/asset-flow/assetflow/-/pipelines).

| Stage | What runs |
| --- | --- |
| Static analysis | Ruff lint/format, ty, mypy, Pyrefly, Import Linter, and a Bandit security job per Python service. Bandit fails on medium or high severity and publishes JSON. |
| Unit | Python suites run with two workers. Nuxt typechecking, Vitest unit tests and Prettier run in the frontend job. |
| Integration | Auth and asset pytest suites run against disposable PostgreSQL and MongoDB containers. The worker currently has no standalone integration suite. |
| Coverage | Combine each Python service's unit and integration data before writing Cobertura and HTML. |
| Publish | On protected `develop`, build the four Linux AMD64 images and publish them by Git SHA. Each job preserves its OCI digest as an artifact. |
| E2E | Start a disposable Compose stack using those four published images and run the authenticated gateway tests. The browser and stress suites remain available locally. |
| Deploy | An optional manual Helm job runs on the machine that owns the existing Minikube cluster. |

GitLab's **Tests** tab uses JUnit files from unit, integration and gateway jobs.
JUnit records test cases and outcomes. **Coverage** uses Cobertura XML for line
annotations in merge request diffs. The Python coverage job prints one weighted
line percentage for the pipeline and badge. It counts covered lines across all
three services after merging overlapping unit and integration hits. Frontend
Istanbul coverage is a separate Cobertura artifact. Download `reports/coverage`
or `reports/frontend` for the detailed HTML reports. Allure results remain
available under the test job artifacts. Gateway E2E exercises release containers
as a black box, so it contributes test results without instrumenting those images.

## Local CI runner

The protected, project-scoped Ubuntu Runner runs one job at a time and
accepts untagged jobs. Disable GitLab-hosted instance runners if it is the
only executor. A protected runner serves protected refs. Unprotected feature
branches need another runner before they can execute checks.

Docker runs inside the guest. The runner does not mount its Docker socket
or guest directories into jobs. Integration jobs use disposable PostgreSQL
and MongoDB services on the job network. Their credentials are fixtures.
Local integration runs use Testcontainers unless disposable database URLs
are supplied through the CI fixture variables.

Under `[runners.docker]` use the BuildKit image digest from
`publish:images.image` in `.gitlab-ci.yml`. Keep Docker services unprivileged:

```toml
privileged = true
allowed_privileged_images = ["docker.io/moby/buildkit@sha256:<digest>"]
services_privileged = false
```

For the prepared Ubuntu guest, register from Windows PowerShell 7:

```powershell
pwsh -NoProfile -File utilites/register-lab-runner.ps1
```

Paste the runner authentication token into the masked local prompt.
The helper sends it over loopback SSH and verifies registration.

## Deploy an approved revision

Start the existing local `assetflow` Minikube profile, confirm the platform
release is healthy, and free port 8080 for the smoke test. Run in PowerShell 7
with Helm, kubectl and uv available:

```powershell
./utilites/deploy-minikube.ps1 -Revision '<full commit SHA from a green pipeline>'
```

Add `-RenderOnly` to validate the manifests offline. The live script explicitly
selects the `assetflow` context and namespace, keeps the release values, verifies
the four deployment image references, and starts a temporary loopback forward
for the gateway smoke test. The smoke test creates disposable test identities
and moves its test asset to trash.

Both the gateway E2E and manual deploy jobs use a dedicated **protected project Runner** with the
`assetflow-deploy` tag and **Run untagged jobs** disabled. Register it with the
`shell` executor and `pwsh`, and run it as the Windows user who owns the
Minikube context. Make Helm, kubectl, uv and a running Linux-container Docker Desktop backend
available to that runner. Compose uses port 8080 for the disposable gateway.
The existing Ubuntu CI runner cannot use the Windows Kubernetes context.
After the Windows runner is online, set the protected GitLab CI/CD variable
`ASSETFLOW_WINDOWS_RUNNER` to `1`. The two jobs appear on the next protected
default-branch pipeline. The manual deployment becomes available after the
gateway E2E job passes.

Review [the Kubernetes upgrade notes](kubernetes.md) before rollback.
A Helm rollback does not reverse database migrations.
