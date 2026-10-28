param([int]$DurationSeconds = 300)
$ErrorActionPreference = 'Stop'
if ($DurationSeconds -ne 300) { throw 'This test is fixed at 300 seconds.' }
$ruleName = 'AC12-POC-SIM-CLOUD-OUTAGE'
$evidenceDir = Join-Path $PSScriptRoot 'evidence'
New-Item -ItemType Directory -Path $evidenceDir -Force | Out-Null
$statusPath = Join-Path $evidenceDir 'outage-status.json'
$timelinePath = Join-Path $evidenceDir 'outage-timeline.jsonl'
$goPath = Join-Path $evidenceDir 'outage-start.signal'
if (Test-Path -LiteralPath $goPath) { throw 'Old start signal exists; inspect the prior test before running.' }
if (Get-NetFirewallRule -Name $ruleName -ErrorAction SilentlyContinue) { throw 'Test rule already exists; inspect it before running.' }
$cloudHost = 'aws-0-ap-northeast-2.pooler.supabase.com'
$gatewayProgram = 'C:\ignite\lib\runtime\jre-win\bin\java.exe'
if (-not (Test-Path -LiteralPath $gatewayProgram)) { throw 'Expected Ignition Gateway runtime is absent.' }
$addresses = @(Resolve-DnsName -Name $cloudHost | Where-Object { $_.Type -in @('A','AAAA') } | Select-Object -ExpandProperty IPAddress -Unique)
if ($addresses.Count -eq 0) { throw 'No pooler addresses resolved.' }
$state = [ordered]@{ test='SIM_ONLY'; host=$cloudHost; port=5432; program=$gatewayProgram; addresses=$addresses; rule=$ruleName; duration_seconds=$DurationSeconds; state='prepared' }
function Save-State([string]$phase) {
    $state.state=$phase
    $state.updated_at=[DateTimeOffset]::UtcNow.ToString('o')
    $state | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $statusPath -Encoding UTF8
    ($state | ConvertTo-Json -Depth 5 -Compress) | Add-Content -LiteralPath $timelinePath -Encoding UTF8
}
try {
    Save-State 'armed'
    $armDeadline=[DateTimeOffset]::UtcNow.AddMinutes(10)
    while (-not (Test-Path -LiteralPath $goPath)) {
        if ([DateTimeOffset]::UtcNow -gt $armDeadline) { throw 'Timed out waiting for the start signal; no outage applied.' }
        Start-Sleep -Seconds 1
    }
    New-NetFirewallRule -Name $ruleName -DisplayName $ruleName -Direction Outbound -Action Block -Protocol TCP -RemotePort 5432 -RemoteAddress $addresses -Program $gatewayProgram -Profile Any | Out-Null
    $state.block_started_at=[DateTimeOffset]::UtcNow.ToString('o')
    Save-State 'blocked'
    # Runs independently of the agent/UI and always attempts exact-rule cleanup.
    Start-Sleep -Seconds $DurationSeconds
} catch {
    $state.error=$_.Exception.Message
    Save-State 'error'
    throw
} finally {
    Get-NetFirewallRule -Name $ruleName -ErrorAction SilentlyContinue | Remove-NetFirewallRule
    $state.restored_at=[DateTimeOffset]::UtcNow.ToString('o')
    $state.rule_remaining=[bool](Get-NetFirewallRule -Name $ruleName -ErrorAction SilentlyContinue)
    Save-State 'restored'
}
