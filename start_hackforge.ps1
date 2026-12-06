# HackForge — Launch Script (FastAPI Backend + Streamlit Frontend)
$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$PythonExe = Join-Path $RootDir ".venv\Scripts\python.exe"
$StreamlitExe = Join-Path $RootDir ".venv\Scripts\streamlit.exe"

if (-not (Test-Path $PythonExe)) {
    Write-Error "Virtual environment not found at .venv. Run 'python -m venv .venv' and install backend/requirements.txt."
    exit 1
}

Write-Host "Starting HackForge FastAPI Backend on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
$BackendProc = Start-Process -FilePath $PythonExe `
    -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000" `
    -WorkingDirectory (Join-Path $RootDir "backend") `
    -PassThru

Start-Sleep -Seconds 2

Write-Host "Starting HackForge Streamlit Studio on http://127.0.0.1:8501 ..." -ForegroundColor Green
try {
    & $StreamlitExe run (Join-Path $RootDir "frontend\streamlit_app.py") --server.port 8501
}
finally {
    if ($BackendProc -and -not $BackendProc.HasExited) {
        Write-Host "Stopping FastAPI Backend..." -ForegroundColor Yellow
        Stop-Process -Id $BackendProc.Id -Force
    }
}
