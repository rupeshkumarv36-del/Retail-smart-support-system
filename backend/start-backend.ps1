#!/usr/bin/env pwsh
# Start RetailSense backend from the backend folder.
# Usage: Open PowerShell, cd to project root, then:
#   frontend\backend\start-backend.ps1

Push-Location -LiteralPath $PSScriptRoot
try {
    Write-Host "Starting RetailSense backend from $PSScriptRoot"
    # Prefer using the activated venv if present (check in backend/ first, then parent)
    if (Test-Path -LiteralPath ".venv\Scripts\Activate.ps1") {
        Write-Host "Activating .venv virtual environment in backend/"
        & .\.venv\Scripts\Activate.ps1
    } elseif (Test-Path -LiteralPath "..\.venv\Scripts\Activate.ps1") {
        Write-Host "Activating .venv virtual environment in parent directory"
        & ..\.\venv\Scripts\Activate.ps1
    }

    # Ensure we run uvicorn using the current python environment
    python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
}
finally {
    Pop-Location
}
