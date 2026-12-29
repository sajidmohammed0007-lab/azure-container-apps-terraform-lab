$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$private = Join-Path $env:LOCALAPPDATA 'AzureLabs\readiness-lab'
$selectRun = ''
if ($env:READINESS_RUN -eq 'route') {
    $private = Join-Path $private 'route'
    $selectRun = "import os;os.environ['READINESS_RUN']='route';"
}
$name = 'ReadinessLab-Test-' + [guid]::NewGuid()
$action = New-ScheduledTaskAction -Execute "$root\.venv\Scripts\python.exe" -Argument ('-I -c "' + $selectRun + 'import runpy,sys;sys.path.insert(0,''tools'');sys.argv=[''guard'',''test''];runpy.run_path(''tools/guard.py'',run_name=''__main__'')"') -WorkingDirectory $root
$settings = New-ScheduledTaskSettingsSet -WakeToRun -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName $name -Action $action -Settings $settings -Trigger (New-ScheduledTaskTrigger -Once -At (Get-Date).AddSeconds(10)) | Out-Null
try {
    $stop = (Get-Date).AddMinutes(4)
    do {
        Start-Sleep 5
        $info = Get-ScheduledTaskInfo $name
        if ((Get-Date) -gt $stop) {throw 'Task timeout'}
    } until ($info.LastRunTime -gt $stop.AddMinutes(-4.1) -and (Get-ScheduledTask $name).State -ne 'Running')
    if ($info.LastTaskResult -ne 0) { throw "Rehearsal failed $($info.LastTaskResult)" }
    Write-Host 'Scheduled inventory and workspace check passed'
} finally { Unregister-ScheduledTask -TaskName $name -Confirm:$false }
