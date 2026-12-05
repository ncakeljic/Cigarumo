# Holt die Datenbank-Backups vom Pi auf den PC (Ordner Dokumente\Cigarumo-Backups).
# Der Pi legt jede Nacht um 03:30 ein Backup an und behaelt die letzten 14.
# Tipp: In der Windows-Aufgabenplanung woechentlich ausfuehren lassen.
param([string]$Target = "nikol@cigarumo.local")
$ErrorActionPreference = "Stop"

$dest = Join-Path ([Environment]::GetFolderPath("MyDocuments")) "Cigarumo-Backups"
New-Item -ItemType Directory -Force -Path $dest | Out-Null

# Vorher ein frisches Backup erzeugen
ssh $Target "curl -s -X POST http://127.0.0.1/api/backup >/dev/null || true"
scp "${Target}:~/cigarumo-data/backups/*.db" $dest
if ($LASTEXITCODE -ne 0) { throw "Kopieren fehlgeschlagen" }
Write-Host "Backups liegen in $dest" -ForegroundColor Green
