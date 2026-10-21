$ErrorActionPreference = 'Stop'
$projectPath = Split-Path -Parent $MyInvocation.MyCommand.Path

# Prefer the project virtual environment; fall back to the Windows "py" launcher.
$venvPython = Join-Path $projectPath '.venv\Scripts\python.exe'
if (Test-Path -LiteralPath $venvPython) {
    $python = @($venvPython)
} elseif (Get-Command py -ErrorAction SilentlyContinue) {
    $python = @('py')
} else {
    throw 'Python not found. Create .venv and install requirements.txt (see README.md).'
}

function Invoke-Step([string]$Label, [string[]]$Arguments) {
    Write-Host "`n=== $Label ===" -ForegroundColor Cyan
    & $python[0] @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Label failed with exit code $LASTEXITCODE" }
}

Push-Location $projectPath
try {
    if (-not (Test-Path (Join-Path $projectPath 'data\raw\olist_orders_dataset.csv'))) {
        Write-Host '=== 1. Download raw data ===' -ForegroundColor Cyan
        & (Join-Path $projectPath 'scripts\download_data.ps1')
    }
    Invoke-Step '2. Build DuckDB, run SQL, write reports' @('run_analysis.py')
    Invoke-Step '3. Tests' @('-m', 'pytest', '-q')
}
finally {
    Pop-Location
}
