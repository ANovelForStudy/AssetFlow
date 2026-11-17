param(
    [ValidateSet('start', 'prepare', 'images', 'deploy', 'status', 'forward', 'stop')]
    [string]$Action = 'status',
    [string]$Tag = 'k8s-local',
    [switch]$Build,
    [string]$Service = 'gateway',
    [int]$Port = 8080
)

$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root

function Run([string]$Program, [string[]]$Arguments) {
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program failed with exit code $LASTEXITCODE" }
}

switch ($Action) {
    'start' {
        Run 'minikube' @('start', '-p', 'assetflow', '--driver=docker', '--cpus=4', '--memory=6144', '--kubernetes-version=v1.35.1', '--keep-context')
    }
    'prepare' {
        Run 'uv' @('run', '--project', 'auth-service', 'python', 'utilites/bootstrap.py')
        Run 'uv' @('run', '--project', 'auth-service', 'python', 'utilites/kubernetes.py', 'prepare')
    }
    'images' {
        $arguments = @('run', '--project', 'auth-service', 'python', 'utilites/kubernetes.py', 'images', '--tag', $Tag)
        if ($Build) { $arguments += '--build' }
        Run 'uv' $arguments
    }
    'deploy' {
        $helm = if (Get-Command helm -ErrorAction SilentlyContinue) { 'helm' } else { Join-Path $root '.local/tools/windows-amd64/helm.exe' }
        if (!(Test-Path $helm) -and $helm -ne 'helm') { throw 'Install Helm first; see docs/kubernetes.md.' }
        Run $helm @('lint', '--strict', 'infrastructure/helm/platform', 'infrastructure/helm/applications')
        Run $helm @('upgrade', '--install', 'assetflow-platform', 'infrastructure/helm/platform', '--kube-context', 'assetflow', '-n', 'assetflow', '--wait', '--timeout', '15m')
        $arguments = @('upgrade', '--install', 'assetflow', 'infrastructure/helm/applications', '--kube-context', 'assetflow', '-n', 'assetflow', '--wait', '--timeout', '10m')
        foreach ($name in @('auth-service', 'asset-service', 'worker-service', 'gateway')) {
            $arguments += @('--set-string', "components.$name.container.image=assetflow-${name}:$Tag")
        }
        Run $helm $arguments
    }
    'status' {
        Run 'kubectl' @('--context', 'assetflow', '-n', 'assetflow', 'get', 'pods,svc,pvc,jobs')
    }
    'forward' {
        $ports = @{gateway=8080; grafana=3000; prometheus=9090; jaeger=16686; kibana=5601; rabbitmq=15672; 'object-storage'=12535}
        if (!$ports.ContainsKey($Service)) { throw 'Choose a documented UI service.' }
        Run 'kubectl' @('--context', 'assetflow', '-n', 'assetflow', 'port-forward', "service/$Service", "${Port}:$($ports[$Service])", '--address=127.0.0.1')
    }
    'stop' { Run 'minikube' @('stop', '-p', 'assetflow') }
}
