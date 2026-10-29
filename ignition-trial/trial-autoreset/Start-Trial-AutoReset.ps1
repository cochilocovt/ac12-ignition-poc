param(
    [string]$NodeExecutable = "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin\node.exe",
    [string]$NodeModules = "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\node_modules"
)
$ErrorActionPreference = 'Stop'
$stateDir = Join-Path $env:USERPROFILE '.codex\private\ac12-ignition-poc\trial-autoreset'
$credentialsFile = Join-Path $env:USERPROFILE '.codex\private\ac12-ignition-poc\credentials.local.json'
if (-not (Test-Path -LiteralPath $NodeExecutable)) { throw 'Node.js runtime is unavailable.' }
if (-not (Test-Path -LiteralPath (Join-Path $NodeModules 'playwright'))) { throw 'Playwright is unavailable.' }
if (-not (Test-Path -LiteralPath $credentialsFile)) { throw 'The local Ignition credential reference is unavailable.' }
$gateway = Get-CimInstance Win32_Service -Filter "Name='Ignition'"
if ($gateway.State -ne 'Running' -or $gateway.ProcessId -le 0) { throw 'Start the Ignition Gateway service first.' }
New-Item -ItemType Directory -Path $stateDir -Force | Out-Null
$lockPath = Join-Path $stateDir 'worker.lock'
if (Test-Path -LiteralPath $lockPath) {
    $workerId = [int](Get-Content -LiteralPath $lockPath -Raw)
    $existing = Get-Process -Id $workerId -ErrorAction SilentlyContinue
    if ($existing) { Write-Output "Trial auto-reset is already running (PID $workerId)."; return }
    Remove-Item -LiteralPath $lockPath
}
$stopPath = Join-Path $stateDir 'stop.signal'
if (Test-Path -LiteralPath $stopPath) { Remove-Item -LiteralPath $stopPath }
$configPath = Join-Path $stateDir 'runtime.json'
@{stateDir=$stateDir; credentialsFile=$credentialsFile; gatewayPid=[int]$gateway.ProcessId; nodeModules=$NodeModules} |
    ConvertTo-Json | Set-Content -LiteralPath $configPath -Encoding UTF8
$scriptPath = Join-Path $PSScriptRoot 'trial-autoreset.cjs'
$worker = Start-Process -FilePath $NodeExecutable -WindowStyle Hidden -WorkingDirectory $PSScriptRoot -PassThru `
    -ArgumentList @(('"'+$scriptPath+'"'), ('"'+$configPath+'"')) `
    -RedirectStandardOutput (Join-Path $stateDir 'worker.stdout.log') `
    -RedirectStandardError (Join-Path $stateDir 'worker.stderr.log')
Write-Output "Trial auto-reset started (PID $($worker.Id)). Status: $(Join-Path $stateDir 'status.json')"
