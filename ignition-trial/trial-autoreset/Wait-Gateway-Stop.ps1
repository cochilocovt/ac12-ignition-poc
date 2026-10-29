param([Parameter(Mandatory=$true)][int]$GatewayProcessId)
$ErrorActionPreference = 'Stop'
$source = 'AC12TrialGatewayState'
$watcher = $null
try {
    $service = Get-CimInstance Win32_Service -Filter "Name='Ignition'"
    if (-not $service -or $service.State -ne 'Running' -or $service.ProcessId -ne $GatewayProcessId) { exit 0 }
    $displayName = $service.DisplayName
    if ($displayName -notmatch '^[A-Za-z0-9 _-]+$') { throw 'Unsupported service display name.' }
    # Subscribe to SCM state/termination notifications, not the protected process handle.
    # No periodic service queries or Gateway webpage checks occur during the wait.
    $xpath = "*[System[Provider[@Name='Service Control Manager'] and (EventID=7036 or EventID=7031 or EventID=7034)]] and *[EventData[Data[@Name='param1']='$displayName']]"
    $query = [System.Diagnostics.Eventing.Reader.EventLogQuery]::new('System',[System.Diagnostics.Eventing.Reader.PathType]::LogName,$xpath)
    $watcher = [System.Diagnostics.Eventing.Reader.EventLogWatcher]::new($query)
    Register-ObjectEvent -InputObject $watcher -EventName EventRecordWritten -SourceIdentifier $source | Out-Null
    $watcher.Enabled = $true
    while ($true) {
        # Also closes the small race between taking the original PID and subscribing.
        $service = Get-CimInstance Win32_Service -Filter "Name='Ignition'"
        if (-not $service -or $service.State -ne 'Running' -or $service.ProcessId -ne $GatewayProcessId) { exit 0 }
        $notification = Wait-Event -SourceIdentifier $source
        if ($notification.SourceEventArgs.EventException) { throw 'Service-state event stream failed.' }
        if ($notification.SourceEventArgs.EventRecord) { $notification.SourceEventArgs.EventRecord.Dispose() }
        Remove-Event -EventIdentifier $notification.EventIdentifier
    }
} catch {
    exit 2
} finally {
    Unregister-Event -SourceIdentifier $source -ErrorAction SilentlyContinue
    if ($watcher) { $watcher.Enabled=$false; $watcher.Dispose() }
}
