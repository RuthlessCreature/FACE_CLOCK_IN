param(
    [switch]$SkipInstall
)

$ErrorActionPreference = "Stop"

$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $projectRoot

$venvPython = Join-Path $projectRoot ".venv\Scripts\python.exe"
$createdVenv = $false
if (-not (Test-Path $venvPython)) {
    python -m venv .venv
    $createdVenv = $true
}

if (-not (Test-Path $venvPython)) {
    throw "Virtual environment creation failed. Please confirm Python is installed."
}

$venvPyVersion = (& $venvPython -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')").Trim()
if ($venvPyVersion -notin @("3.10", "3.11", "3.12")) {
    Write-Host "Detected Python $venvPyVersion in existing .venv, recreating with current python..."
    Remove-Item -Recurse -Force .venv
    python -m venv .venv
    $createdVenv = $true
    $venvPyVersion = (& $venvPython -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')").Trim()
}

if ($venvPyVersion -notin @("3.10", "3.11", "3.12")) {
    throw "Current python created .venv as $venvPyVersion. Please activate a Python 3.10/3.11/3.12 env first (e.g. conda activate faceclock), then rerun."
}

if ($createdVenv -or -not $SkipInstall) {
    & $venvPython -m pip install --upgrade pip
    & $venvPython -m pip install -r requirements.local.txt
}

New-Item -ItemType Directory -Force -Path (Join-Path $projectRoot "data\sqlite") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $projectRoot "data\video") | Out-Null

$sqlitePath = (Join-Path $projectRoot "data\sqlite\faceclock.db") -replace "\\", "/"
$videoPath = (Join-Path $projectRoot "data\video") -replace "\\", "/"
$pythonPath = (Join-Path $projectRoot "backend") -replace "\\", "/"

$apiCommand = @"
Set-Location '$projectRoot'
`$env:PYTHONPATH='$pythonPath'
`$env:SQLALCHEMY_DATABASE_URI='sqlite:///$sqlitePath'
`$env:VIDEO_STORAGE_PATH='$videoPath'
& '$venvPython' backend/scripts/init_db.py
& '$venvPython' backend/scripts/seed_admin.py
& '$venvPython' -m uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000
"@

$frontendCommand = @"
Set-Location '$projectRoot/frontend'
if (-not (Test-Path node_modules)) { npm install }
npm run dev -- --host 0.0.0.0 --port 5173
"@

Start-Process powershell -ArgumentList @("-NoExit", "-Command", $apiCommand) | Out-Null
Start-Process powershell -ArgumentList @("-NoExit", "-Command", $frontendCommand) | Out-Null

Write-Host "Backend API: http://localhost:8000/api/v1"
Write-Host "Frontend:    http://localhost:5173"
