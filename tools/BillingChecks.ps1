# Run only after verified closure. The scheduled entry point performs a cost query only.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$private = Join-Path $env:LOCALAPPDATA 'AzureLabs\readiness-lab'
$selectRun = ''
if ($env:READINESS_RUN -eq 'route') {
    $private = Join-Path $private 'route'
    $selectRun = "import os;os.environ['READINESS_RUN']='route';"
}
$ticket = Get-Content -Raw "$private\session.json" | ConvertFrom-Json
$closed = [DateTimeOffset]::Parse((Get-Content -Raw "$private\closure.txt"))
$action = New-ScheduledTaskAction -Execute "$root\.venv\Scripts\python.exe" -Argument ('-I -c "' + $selectRun + 'import sys;sys.path.insert(0,''tools'');import billing;billing.check()"') -WorkingDirectory $root
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 5)
foreach ($hours in 24,48) {
    $name = "ReadinessCost-$($ticket.start)-$hours"
    $when = $closed.AddHours($hours).LocalDateTime
    if ($when -le (Get-Date)) {throw 'Past due. Run the read-only billing command now.'}
    if (!(Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue)) {
        $trigger = New-ScheduledTaskTrigger -Once -At $when
        $trigger.EndBoundary = $when.AddHours(23).ToString('s')
        $settings.DeleteExpiredTaskAfter = 'PT1H'
        Register-ScheduledTask -TaskName $name -Action $action -Settings $settings -Trigger $trigger | Out-Null
    }
    (Get-ScheduledTaskInfo $name).NextRunTime.ToUniversalTime().ToString('o')
}
