$ErrorActionPreference = 'Stop'
Push-Location (Split-Path $PSScriptRoot -Parent)
try {
    git config --local core.hooksPath .githooks
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    Write-Host 'Pre-push checks enabled. Requires PowerShell 7, uv and Bun on PATH.'
} finally {
    Pop-Location
}
