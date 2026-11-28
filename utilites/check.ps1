param(
    [ValidateSet('all', 'auth-service', 'asset-service', 'worker-service')]
    [string]$Service = 'all'
)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
$services = if ($Service -eq 'all') {
    @('auth-service', 'asset-service', 'worker-service')
} else {
    @($Service)
}
$failed = $false

foreach ($currentService in $services) {
    Push-Location (Join-Path $projectRoot $currentService)
    try {
        Write-Host "Checking $currentService"
        uv run ty check src tests
        if ($LASTEXITCODE -ne 0) { $failed = $true }
        uv run mypy src tests
        if ($LASTEXITCODE -ne 0) { $failed = $true }
        $ruffPaths = @('src', 'tests', 'pyproject.toml')
        if (Test-Path -LiteralPath 'alembic' -PathType Container) {
            $ruffPaths += 'alembic'
        }
        uv run ruff check @ruffPaths
        if ($LASTEXITCODE -ne 0) { $failed = $true }
        uv run ruff format --check @ruffPaths
        if ($LASTEXITCODE -ne 0) { $failed = $true }
        uv run lint-imports
        if ($LASTEXITCODE -ne 0) { $failed = $true }
        uv run pytest tests/unit -n 2 --cov=src --cov-report=term-missing:skip-covered -q
        if ($LASTEXITCODE -ne 0) { $failed = $true }
    } finally {
        Pop-Location
    }
}

if ($Service -eq 'all') {
    $utilities = Join-Path $projectRoot 'utilites'
    $authProject = Join-Path $projectRoot 'auth-service'
    uv run --directory $authProject ruff check $utilities
    if ($LASTEXITCODE -ne 0) { $failed = $true }
    uv run --directory $authProject ruff format --check $utilities
    if ($LASTEXITCODE -ne 0) { $failed = $true }

    Push-Location (Join-Path $projectRoot 'frontend')
    try {
        bun --bun node_modules/nuxt/bin/nuxt.mjs typecheck
        if ($LASTEXITCODE -ne 0) { $failed = $true }
        bun --bun node_modules/nuxt/bin/nuxt.mjs prepare
        if ($LASTEXITCODE -ne 0) { $failed = $true }
        bun --bun node_modules/vitest/vitest.mjs run
        if ($LASTEXITCODE -ne 0) { $failed = $true }
        bun run format:check
        if ($LASTEXITCODE -ne 0) { $failed = $true }
    } finally {
        Pop-Location
    }
}

if ($failed) { exit 1 }
