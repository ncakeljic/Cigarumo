# Cigarumo per Git auf den Raspberry Pi bringen.
# Der Pi holt den Stand von GitHub (origin/main), baut den Container neu und startet ihn.
# Aufruf:  .\deploy.ps1            oder  .\deploy.ps1 -Target nikol@192.168.178.50
param([string]$Target = "nikol@cigarumo.local")
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

# Warnen, wenn lokale Aenderungen noch nicht auf GitHub sind
$dirty = git status --porcelain
if ($dirty) {
    Write-Host "Achtung: Es gibt Aenderungen, die noch nicht committet sind - sie kommen NICHT auf den Pi." -ForegroundColor Yellow
}
git fetch origin --quiet 2>$null
$ahead = git rev-list --count origin/main..HEAD 2>$null
if ($ahead -and [int]$ahead -gt 0) {
    Write-Host "Achtung: $ahead Commit(s) sind noch nicht gepusht. Erst 'git push' ausfuehren." -ForegroundColor Yellow
    $answer = Read-Host "Trotzdem den GitHub-Stand deployen? (j/n)"
    if ($answer -ne "j") { exit 1 }
}

Write-Host "Deploye GitHub-Stand auf $Target ..." -ForegroundColor Cyan
ssh $Target "set -e; mkdir -p ~/cigarumo-data; cd ~/cigarumo; git fetch origin; git reset --hard origin/main; git clean -fd; docker compose up -d --build; docker image prune -f >/dev/null; docker compose ps"
if ($LASTEXITCODE -ne 0) { throw "Deploy fehlgeschlagen (Exitcode $LASTEXITCODE)" }
Write-Host "Fertig: http://cigarumo.local" -ForegroundColor Green
