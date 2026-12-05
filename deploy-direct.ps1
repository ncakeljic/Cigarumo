# Cigarumo direkt vom PC auf den Raspberry Pi kopieren - ohne Commit, z. B. zum schnellen Testen.
# Ersetzt den Code-Ordner ~/cigarumo auf dem Pi (ausser .git) durch Deinen lokalen Stand.
# Die Daten in ~/cigarumo-data bleiben unberuehrt. Beim naechsten .\deploy.ps1 gilt wieder der GitHub-Stand.
# Aufruf:  .\deploy-direct.ps1      oder  .\deploy-direct.ps1 -Target nikol@192.168.178.50
param([string]$Target = "nikol@cigarumo.local")
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$archive = Join-Path $env:TEMP "cigarumo-deploy.tar.gz"
if (Test-Path $archive) { Remove-Item $archive }

Write-Host "Packe lokalen Stand ..." -ForegroundColor Cyan
tar -czf $archive --exclude=.git --exclude=node_modules --exclude=.svelte-kit --exclude=build `
    --exclude=__pycache__ --exclude=.pytest_cache --exclude=.venv --exclude=data -C $PSScriptRoot .
if ($LASTEXITCODE -ne 0) { throw "Packen fehlgeschlagen" }

Write-Host "Kopiere auf $Target ..." -ForegroundColor Cyan
scp $archive "${Target}:/tmp/cigarumo-deploy.tar.gz"
if ($LASTEXITCODE -ne 0) { throw "Kopieren fehlgeschlagen" }

Write-Host "Baue und starte auf dem Pi ..." -ForegroundColor Cyan
ssh $Target "set -e; mkdir -p ~/cigarumo ~/cigarumo-data; cd ~/cigarumo; find . -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf {} +; tar -xzf /tmp/cigarumo-deploy.tar.gz; rm /tmp/cigarumo-deploy.tar.gz; docker compose up -d --build; docker image prune -f >/dev/null; docker compose ps"
if ($LASTEXITCODE -ne 0) { throw "Deploy fehlgeschlagen (Exitcode $LASTEXITCODE)" }
Remove-Item $archive
Write-Host "Fertig: http://cigarumo.local  (direkt kopierter Stand)" -ForegroundColor Green
