$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true

$projectRoot = Split-Path $PSScriptRoot -Parent
$key = Join-Path $projectRoot '.local/assetflow-lab-ssh'
$knownHosts = Join-Path $projectRoot '.local/assetflow-lab-known-hosts'
$sshOptions = @(
    '-o', 'BatchMode=yes',
    '-o', 'IdentitiesOnly=yes',
    '-o', 'StrictHostKeyChecking=yes',
    '-o', "UserKnownHostsFile=$knownHosts",
    '-o', 'ConnectTimeout=8',
    '-i', $key,
    '-p', '2224',
    'ubuntu@127.0.0.1'
)

ssh @sshOptions 'test "$(hostname)" = assetflow-lab && command -v gitlab-runner >/dev/null'

$register = @'
set -eu
if sudo -n grep -Fqx '[[runners]]' /etc/gitlab-runner/config.toml 2>/dev/null; then
    printf '%s\n' 'A runner is already registered in this VM.' >&2
    exit 1
fi
IFS= read -r token
token="$(printf '%s' "$token" | tr -d '\r')"
case "$token" in
    glrt-*) ;;
    *) printf '%s\n' 'Expected a GitLab runner authentication token.' >&2; exit 1 ;;
esac
export CI_SERVER_TOKEN="$token"
unset token
sudo -n --preserve-env=CI_SERVER_TOKEN gitlab-runner register --non-interactive \
    --url https://gitlab.com \
    --executor docker \
    --docker-image python:3.13-slim
unset CI_SERVER_TOKEN
sudo -n systemctl enable --now gitlab-runner
sudo -n gitlab-runner verify
'@

$secret = Read-Host 'Paste the GitLab runner authentication token' -AsSecureString
try {
    [System.Net.NetworkCredential]::new('', $secret).Password | ssh @sshOptions $register
} finally {
    $secret.Dispose()
}
