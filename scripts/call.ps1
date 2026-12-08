# Call one MCP tool from the command line.
# Example:
#   .\scripts\call.ps1 demo-sales-token query_metric '{"metric_name":"net_revenue"}'
param(
  [Parameter(Mandatory = $true)][string]$Token,
  [Parameter(Mandatory = $true)][string]$Tool,
  [Parameter(Mandatory = $false)][string]$Args = "{}"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$env:PYTHONPATH = Join-Path $root "src"

python -m workbenchbridge --config config/config.json call --tool $Tool --user $Token --args $Args
