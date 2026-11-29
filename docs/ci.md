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
