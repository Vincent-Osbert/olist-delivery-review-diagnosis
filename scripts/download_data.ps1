# Download the Olist archive from Kaggle's public endpoint (no token needed) and extract it to data/raw.
# Usage (from the project root):  powershell -ExecutionPolicy Bypass -File scripts/download_data.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$raw = Join-Path $root "data\raw"
$zip = Join-Path $raw "olist_brazilian_ecommerce.zip"
New-Item -ItemType Directory -Force $raw | Out-Null
Invoke-WebRequest -Uri "https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce" -OutFile $zip
Expand-Archive -Path $zip -DestinationPath $raw -Force
Write-Host "Extracted to $raw. Next: py run_analysis.py"
