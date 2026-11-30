param(
    [Parameter(Mandatory)]
    [ValidatePattern('^[0-9a-f]{40}$')]
    [string]$Revision,

    [switch]$RenderOnly
)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$root = Split-Path $PSScriptRoot -Parent
$chart = Join-Path $root 'infrastructure/helm/applications'
$helm = (Get-Command helm -ErrorAction SilentlyContinue).Source
if (-not $helm) {
    $helm = Join-Path $root '.local/tools/windows-amd64/helm.exe'
}
if (-not (Test-Path -LiteralPath $helm)) {
    throw 'Install Helm or add it to PATH.'
}

$context = 'assetflow'
$namespace = 'assetflow'
$components = @('auth-service', 'asset-service', 'worker-service', 'gateway')
$values = @()
foreach ($component in $components) {
    $image = "registry.gitlab.com/asset-flow/assetflow/${component}:$Revision"
    $values += '--set-string', "components.$component.container.image=$image"
}

if ($RenderOnly) {
    & $helm template assetflow $chart -n $namespace @values
    exit $LASTEXITCODE
}

if (Get-NetTCPConnection -LocalPort 8080 -State Listen -ErrorAction SilentlyContinue) {
    throw 'Port 8080 is already in use. Close the existing gateway port-forward first.'
}

kubectl --context $context -n $namespace get service gateway -o name
& $helm upgrade assetflow $chart --kube-context $context -n $namespace --reuse-values @values --wait --timeout 12m
foreach ($component in $components) {
    $expected = "registry.gitlab.com/asset-flow/assetflow/${component}:$Revision"
    $deployed = kubectl --context $context -n $namespace get deployment $component -o 'jsonpath={.spec.template.spec.containers[0].image}'
    if ($deployed -ne $expected) {
        throw "$component deployed an unexpected image."
    }
}

$kubectl = (Get-Command kubectl).Source
$proxy = Start-Process -FilePath $kubectl -ArgumentList @(
    '--context', $context, '-n', $namespace, 'port-forward', 'service/gateway',
    '8080:8080', '--address=127.0.0.1'
) -WindowStyle Hidden -PassThru
try {
    $healthy = $false
    for ($attempt = 0; $attempt -lt 30 -and -not $proxy.HasExited; $attempt++) {
        try {
            $response = Invoke-WebRequest 'http://localhost:8080/login' -TimeoutSec 2
            $healthy = $response.StatusCode -eq 200
        } catch {
            Start-Sleep -Seconds 1
        }
        if ($healthy) { break }
    }
    if (-not $healthy) { throw 'Gateway did not respond through the port-forward.' }
    uv run --locked --project (Join-Path $root 'auth-service') python (Join-Path $PSScriptRoot 'smoke.py')
} finally {
    if (-not $proxy.HasExited) { Stop-Process -Id $proxy.Id }
}
Write-Host "Deployed and verified AssetFlow revision $Revision."
