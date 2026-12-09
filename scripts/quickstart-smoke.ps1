# End-to-end smoke test of the 5-minute quickstart on Windows PowerShell.
# Run from anywhere with an active Python 3.11+ environment:
#   powershell -ExecutionPolicy Bypass -File scripts\quickstart-smoke.ps1
# Exits 0 when every step passes, 1 otherwise. The server it starts is always stopped.
param([int]$Port = 8787, [int]$StartupSeconds = 20)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$env:PYTHONPATH = Join-Path $root "src"
# Demo output contains Chinese text; a cp1252 console would make `call` raise UnicodeEncodeError.
$env:PYTHONIOENCODING = "utf-8"
$config = "config/config.json"
$results = New-Object System.Collections.Generic.List[object]

function Add-Result([string]$Step, [bool]$Ok, [string]$Detail) {
    $results.Add([pscustomobject]@{ Step = $Step; Result = $(if ($Ok) { "PASS" } else { "FAIL" }); Detail = $Detail })
}

function Invoke-Bridge([string[]]$BridgeArgs) {
    # Windows PowerShell 5.1 (and 7 before 7.3) drops embedded double quotes when calling a
    # native program, so escape them; stderr from python must not abort the script either.
    if ($PSVersionTable.PSVersion -lt [version]"7.3") { $BridgeArgs = $BridgeArgs | ForEach-Object { $_ -replace '"', '\"' } }
    $ErrorActionPreference = "Continue"
    $out = & python -m workbenchbridge --config $config @BridgeArgs 2>&1 | Out-String
    return [pscustomobject]@{ Code = $LASTEXITCODE; Output = $out }
}

$server = $null
try {
    $r = Invoke-Bridge @("version")
    Add-Result "version" ($r.Code -eq 0) $r.Output.Trim()

    $r = Invoke-Bridge @("seed-demo")
    Add-Result "seed-demo" ($r.Code -eq 0) "demo databases created"

    if (Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue) {
        throw "port $Port is already in use; stop that process or pass -Port"
    }
    $server = Start-Process -FilePath python -PassThru -WindowStyle Hidden `
        -ArgumentList @("-m", "workbenchbridge", "--config", $config, "serve")
    $health = $null
    $deadline = (Get-Date).AddSeconds($StartupSeconds)
    while ((Get-Date) -lt $deadline -and -not $health) {
        try { $health = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/health" -TimeoutSec 2 } catch { Start-Sleep -Milliseconds 500 }
    }
    Add-Result "GET /health" ($health -and $health.status -eq "ok") $(if ($health) { "status=$($health.status) tools=$($health.tools)" } else { "no answer within $StartupSeconds s" })

    $query = '{"metric_name":"net_revenue","filters":{"period":"2026Q4"}}'
    $r = Invoke-Bridge @("call", "--tool", "query_metric", "--user", "demo-finance-token", "--args", $query)
    Add-Result "permitted query (finance)" ($r.Code -eq 0 -and $r.Output -match "315000" -and $r.Output -notmatch "Policy denied") "net_revenue east=315000 expected"

    $r = Invoke-Bridge @("call", "--tool", "query_metric", "--user", "demo-intern-token", "--args", $query)
    Add-Result "denied query (intern)" ($r.Output -match "-32002") "expects Policy denied -32002"

    $r = Invoke-Bridge @("verify-audit")
    Add-Result "verify-audit" ($r.Code -eq 0 -and $r.Output -match '"valid":\s*true') "audit hash chain"
}
catch {
    Add-Result "error" $false $_.Exception.Message
}
finally {
    if ($server -and -not $server.HasExited) { Stop-Process -Id $server.Id -Force }
}

$results | Format-Table -AutoSize | Out-String | Write-Host
$failed = @($results | Where-Object { $_.Result -eq "FAIL" }).Count
if ($failed) { Write-Host "$failed step(s) failed"; exit 1 }
Write-Host "all $($results.Count) steps passed"
exit 0
