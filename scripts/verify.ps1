# Verify the tamper-evident audit hash chain.
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$env:PYTHONPATH = Join-Path $root "src"

python -m workbenchbridge --config config/config.json verify-audit
