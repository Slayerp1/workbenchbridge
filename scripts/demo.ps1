# Start the local demo: seed data, then run the HTTP MCP server.
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$env:PYTHONPATH = Join-Path $root "src"

python -m workbenchbridge seed-demo
python -m workbenchbridge --config config/config.json serve
