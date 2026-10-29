$ErrorActionPreference = 'Stop'
$stateDir = Join-Path $env:USERPROFILE '.codex\private\ac12-ignition-poc\trial-autoreset'
if (-not (Test-Path -LiteralPath $stateDir)) { Write-Output 'Trial auto-reset is not running.'; return }
Set-Content -LiteralPath (Join-Path $stateDir 'stop.signal') -Value 'stop' -Encoding ASCII
Write-Output 'Stop requested. The Ignition Gateway itself is left running.'
