# Start script for AI Smart Tax Planner & Optimizer (Windows PowerShell)
# Usage: .\start.ps1

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendPython = Join-Path $Root "backend\.venv\Scripts\python.exe"
$NodeDir = "$env:LOCALAPPDATA\Programs\nodejs"

if (-not (Test-Path $BackendPython)) {
    Write-Error "Backend virtual environment not found at $BackendPython. See README.md for setup."
    exit 1
}

if (Test-Path $NodeDir) {
    $env:PATH = "$NodeDir;$env:PATH"
}

Write-Host "Starting FastAPI backend on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
$backendJob = Start-Process -FilePath $BackendPython `
    -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000", "--reload" `
    -WorkingDirectory (Join-Path $Root "backend") `
    -PassThru

Write-Host "Starting React frontend on http://localhost:5173 ..." -ForegroundColor Green
$npmCmd = if (Test-Path "$NodeDir\npm.cmd") { "$NodeDir\npm.cmd" } else { "npm.cmd" }
$frontendJob = Start-Process -FilePath $npmCmd `
    -ArgumentList "run", "dev" `
    -WorkingDirectory (Join-Path $Root "frontend") `
    -PassThru

Write-Host ""
Write-Host "AI Smart Tax Planner & Optimizer is running!" -ForegroundColor Green
Write-Host "  Frontend: http://localhost:5173"
Write-Host "  Backend:  http://127.0.0.1:8000"
Write-Host "  API Docs: http://127.0.0.1:8000/docs"
Write-Host "  Demo Login: demo@smarttax.in / Demo@2026!"
Write-Host ""
Write-Host "Press Ctrl+C in the opened terminal windows to stop the servers."
