$ErrorActionPreference = "Stop"

Write-Host "Starting PDJI backend on http://127.0.0.1:8000" -ForegroundColor Green
conda run -n pdji python -m uvicorn app.main:app --app-dir backend --reload --host 0.0.0.0 --port 8000

