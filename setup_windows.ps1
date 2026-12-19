$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
    throw 'Python Launcher (py) bulunamadi. Python 3.11-3.13 kurun.'
}

py -3.13 -m venv .venv
if ($LASTEXITCODE -ne 0) { throw 'Sanal ortam olusturulamadi.' }

& .\.venv\Scripts\python.exe -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw 'pip guncellenemedi.' }

& .\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
if ($LASTEXITCODE -ne 0) { throw 'Python bagimliliklari yuklenemedi.' }

Write-Host ''
Write-Host 'Durabilis Python ortami hazir.' -ForegroundColor Green
Write-Host 'Etkinlestirmek icin: .\.venv\Scripts\Activate.ps1'
Write-Host 'Test icin: python -m pytest -q'
