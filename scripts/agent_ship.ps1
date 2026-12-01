# DUALIS RAG ship helper (PowerShell analog of scripts/agent_ship.py).
# Usage: pwsh scripts/agent_ship.ps1 -Msg "feat(api): add SSE" -Paths "src/a.py,tests/a.py"
param(
  [Parameter(Mandatory = $true)][string]$Msg,
  [Parameter(Mandatory = $true)][string]$Paths,
  [switch]$Bootstrap
)

$ErrorActionPreference = "Stop"
$branch = (git branch --show-current).Trim()
if (-not $Bootstrap -and -not $branch.StartsWith("agent/")) {
  Write-Output "PUSH_FAILED stage=branch error=14"; exit 14
}

$pathList = $Paths -split '[,\s]+' | Where-Object { $_ -ne "" }
if ($pathList.Count -eq 0) { Write-Output "PUSH_FAILED stage=paths error=13"; exit 13 }

$forbidden = @(".env", "node_modules/", ".venv/", "dist/", "build/", "secrets/", ".pem", ".key")
foreach ($p in $pathList) {
  $n = $p.Replace("\", "/")
  if ($n -eq ".env" -or ($n.EndsWith(".pdf") -and -not $n.StartsWith("tests/fixtures/"))) {
    Write-Output "PUSH_FAILED stage=forbidden error=11"; exit 11
  }
  foreach ($f in $forbidden) { if ($n.Contains($f)) { Write-Output "PUSH_FAILED stage=forbidden error=11"; exit 11 } }
}

if ($Msg -notmatch '^(feat|fix|test|docs|refactor|perf|build|ci|chore|security)(\([a-z0-9-]+\))?: .+') {
  Write-Output "PUSH_FAILED stage=message error=10"; exit 10
}

make verify-fast
if ($LASTEXITCODE -ne 0) { Write-Output "PUSH_FAILED stage=checks error=10"; exit 10 }

git add -- @pathList
if ($LASTEXITCODE -ne 0) { Write-Output "PUSH_FAILED stage=add error=10"; exit 10 }
git commit -m $Msg
if ($LASTEXITCODE -ne 0) { Write-Output "PUSH_FAILED stage=commit error=13"; exit 13 }

git fetch origin
git rebase "origin/$branch"
git push -u origin $branch
if ($LASTEXITCODE -ne 0) { Write-Output "PUSH_FAILED stage=push error=12"; exit 12 }

$local = (git rev-parse HEAD).Trim()
$remote = ((git ls-remote --heads origin $branch) -split '\s+')[0]
if ($local -ne $remote) { Write-Output "PUSH_FAILED stage=sha-mismatch error=12"; exit 12 }
Write-Output "PUSH_OK sha=$local branch=$branch"
exit 0