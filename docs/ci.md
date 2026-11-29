# GitLab CI

GitHub hosts the portfolio repository. Push the same `develop` commits to the
`gitlab` remote to run the [GitLab pipeline](https://gitlab.com/asset-flow/assetflow/-/pipelines).
This repository does not require a GitHub integration token or automatic mirroring.

The pipeline runs Ruff, mypy, ty, Import Linter and parallel pytest for each Python
service. A separate job runs Nuxt type checks, Vitest and Prettier. Python jobs
upload JUnit, Cobertura and Allure results, including when tests fail. Download
the job artifacts and use the [testing guide](testing.md#allure-reports) to
generate an HTML report from the `allure-results` directories.

Branch and merge request pipelines run checks. A passing pipeline for the
protected default branch also builds and publishes four Linux AMD64 images.
The image tags are the full Git commit SHA. Each publish job records the image
digest in its build metadata. The gateway image uses the frontend Dockerfile
and its `gateway` build target.

On GitLab, set `develop` as the default branch, protect it, and enable the
Container Registry. GitLab supplies the Registry credentials at job runtime.
Check the project pipeline page to confirm a GitLab-hosted runner is available.

The Testcontainers, browser and load checks are available locally through
the [testing guide](testing.md). This pipeline does not deploy to a cluster.

## First registration on the local runner

The GitLab project runner uses the tag `assetflow-lab` and accepts untagged
jobs. Keep it protected and locked to AssetFlow, and disable GitLab-hosted
instance runners in the project if the local runner is the only executor.

The prepared Ubuntu guest uses a loopback-only SSH forward on port 2224.
After installing Docker and GitLab Runner in the guest, run from the Windows
repository root:

```powershell
pwsh -NoProfile -File utilites/register-lab-runner.ps1
```

Paste the runner authentication token into the masked local prompt. The helper
sends it over SSH and verifies registration. Keep the token out of Git, CI
variables and shared logs. Run a pipeline on the protected `develop` branch
after allocating enough memory for the build. Limit the VM's Runner to a
single job at a time.

BuildKit's rootless process needs additional permissions on the VM's Docker
executor. It is pinned by digest. On a dedicated protected Runner, configure
this exception under `[runners.docker]`:

```toml
privileged = true
allowed_privileged_images = ["docker.io/moby/buildkit@DIGEST"]
services_privileged = false
```

Replace `DIGEST` with the full `sha256:...` value from `publish:images.image`
in `.gitlab-ci.yml`. The allowlist keeps the test containers unprivileged.
The VM has no host mounts and runs only trusted project jobs.
