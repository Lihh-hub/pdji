$ErrorActionPreference = "Stop"

if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    Write-Host "npm was not found in the current terminal." -ForegroundColor Yellow
    Write-Host "Install Node.js with npm, then run: cd frontend; npm install; npm run dev" -ForegroundColor Yellow
    exit 1
}

Set-Location (Join-Path $PSScriptRoot "..\\frontend")
npm install
npm run dev

