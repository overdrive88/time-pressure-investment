# One-step launcher (Windows): sets everything up the first time, then starts the study.
#   .\run.ps1          start the study at http://localhost:8000
#   .\run.ps1 -Test    run the automated bot tests instead
param([switch]$Test)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

# 1. Find a working Python (3.10+)
$python = $null
foreach ($cand in @(@('py', '-3'), @('python'), @('python3'))) {
    try {
        $v = & $cand[0] $cand[1..($cand.Length)] -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
        if ($LASTEXITCODE -eq 0 -and [version]$v -ge [version]'3.10') { $python = $cand; break }
    } catch {}
}
if (-not $python) {
    Write-Host "Python 3.10 or newer was not found." -ForegroundColor Red
    Write-Host "Install it from https://www.python.org/downloads/ (tick 'Add python.exe to PATH'), then run this again."
    exit 1
}

# 2. Create the virtual environment and install dependencies (first run only)
if (-not (Test-Path '.venv\Scripts\otree.exe')) {
    Write-Host "First-time setup: installing oTree (this takes a minute or two)..." -ForegroundColor Cyan
    & $python[0] $python[1..($python.Length)] -m venv .venv
    & .\.venv\Scripts\python.exe -m pip install --quiet --upgrade pip
    & .\.venv\Scripts\python.exe -m pip install --quiet -r proj\requirements.txt
}

# 3. Run. The venv must be on PATH because devserver launches a second 'otree' process.
$env:PATH = "$PSScriptRoot\.venv\Scripts;$env:PATH"
Set-Location proj
if ($Test) {
    otree test time_pressure_invest
} else {
    Write-Host ""
    Write-Host "Starting the study. Open http://localhost:8000 in your browser. Press Ctrl+C to stop." -ForegroundColor Green
    otree devserver
}
