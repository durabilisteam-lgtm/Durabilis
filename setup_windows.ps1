$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
    throw 'Python Launcher (py) was not found. Install Python 3.11–3.13.'
}

py -3.13 -m venv .venv
if ($LASTEXITCODE -ne 0) { throw 'Could not create the virtual environment.' }

& .\.venv\Scripts\python.exe -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw 'Could not upgrade pip.' }

& .\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
if ($LASTEXITCODE -ne 0) { throw 'Could not install Python dependencies.' }

Write-Host ''
Write-Host 'Durabilis Python environment is ready.' -ForegroundColor Green
Write-Host 'Etkinlestirmek icin: .\.venv\Scripts\Activate.ps1'
Write-Host 'To run tests: python -m pytest -q'
