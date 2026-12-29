$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$private = Join-Path $env:LOCALAPPDATA 'AzureLabs\readiness-lab'
$selectRun = ''
if ($env:READINESS_RUN -eq 'route') {
    $private = Join-Path $private 'route'
    $selectRun = "import os;os.environ['READINESS_RUN']='route';"
}
$ticket = Get-Content -Raw "$private\session.json" | ConvertFrom-Json
$when = [DateTimeOffset]::FromUnixTimeSeconds($ticket.start + 4800).LocalDateTime
if ($when -le (Get-Date)) { throw 'Guard deadline missed' }
$name = "ReadinessLab-$($ticket.start)"
$action = New-ScheduledTaskAction -Execute "$root\.venv\Scripts\python.exe" -Argument ('-I -c "' + $selectRun + 'import runpy,sys;sys.path.insert(0,''tools'');sys.argv=[''guard'',''deadline''];runpy.run_path(''tools/guard.py'',run_name=''__main__'')"') -WorkingDirectory $root
$settings = New-ScheduledTaskSettingsSet -WakeToRun -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -RestartCount 4 -RestartInterval (New-TimeSpan -Minutes 3)
Register-ScheduledTask -TaskName $name -Action $action -Settings $settings -Trigger (New-ScheduledTaskTrigger -Once -At $when) | Out-Null
$next = (Get-ScheduledTaskInfo $name).NextRunTime
if ([math]::Abs(($next - $when).TotalSeconds) -gt 2 -or (Get-ScheduledTask $name).State -ne 'Ready') { throw 'Guard not ready' }
