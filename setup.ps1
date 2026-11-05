param([switch]$Demo)
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    if (-not (Test-Path -LiteralPath '.venv\Scripts\python.exe')) {
        python -m venv .venv
        if ($LASTEXITCODE -ne 0) { throw 'Python virtual environment creation failed.' }
    }
    & '.\.venv\Scripts\python.exe' -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
    & '.\.venv\Scripts\python.exe' -m flask --app 'run:local_app' init-db
    if ($LASTEXITCODE -ne 0) { throw 'Database initialization failed.' }
    if ($Demo) {
        & '.\.venv\Scripts\python.exe' -m flask --app 'run:local_app' seed-demo
        if ($LASTEXITCODE -ne 0) { throw 'Demo setup refused; existing data is preserved.' }
    }
    Write-Host 'Ready. Run .\start.ps1 and open http://127.0.0.1:5000'
} finally { Pop-Location }
