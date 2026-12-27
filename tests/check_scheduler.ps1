# Hosted Windows only. Register an on-demand task for this disposable extraction, never a deployment.
param(
    [Parameter(Mandatory)][string]$Folder,
    [Parameter(Mandatory)][int]$Port,
    [Parameter(Mandatory)][long]$RecordId
)
$ErrorActionPreference = 'Stop'
if ($env:GITHUB_ACTIONS -ne 'true' -or $env:CATALOG_RUNNER_ENVIRONMENT -ne 'github-hosted') {
    throw 'Task rehearsal requires an isolated GitHub-hosted runner.'
}
$name = "Catalog-Rehearsal-$([guid]::NewGuid())"
$exe = Join-Path $Folder 'Katalogos.exe'
$url = "http://127.0.0.1:$Port/"
$marker = 'data-record-id="{0}"' -f $RecordId
$output = Join-Path $Folder 'scheduled.txt'

function Get-CatalogInstance {
    Get-Process -Name Katalogos -ErrorAction SilentlyContinue | Where-Object Path -eq $exe
}

function Confirm-CatalogListener {
    $servers = @(Get-CatalogInstance)
    $socket = Get-NetTCPConnection -LocalPort $Port -LocalAddress 127.0.0.1 -State Listen
    if ($servers.Count -ne 1 -or $servers[0].Id -ne $socket.OwningProcess) {
        throw 'Expected a single listener owned by the extracted server.'
    }
    $page = Invoke-WebRequest -Uri $url -TimeoutSec 5
    if (!$page.Content.Contains($marker)) { throw 'Scheduled launcher opened the wrong catalog.' }
    $log = Get-Content -LiteralPath $output -Raw
    if (!$log.Contains("Serving at $url") -or $log.Contains('LAUNCH ')) {
        throw 'Expected a ready server without a browser request.'
    }
    return $servers[0].Id
}

function Start-CatalogTask {
    Start-ScheduledTask -TaskName $name
    $until = [DateTime]::UtcNow.AddSeconds(35)
    while ([DateTime]::UtcNow -lt $until) {
        if (Test-Path -LiteralPath $output) {
            if (Select-String -LiteralPath $output -SimpleMatch "Serving at $url" -Quiet) {
                return (Confirm-CatalogListener)
            }
        }
        Start-Sleep -Milliseconds 250
    }
    throw "Scheduled launch failed. Task result $((Get-ScheduledTaskInfo -TaskName $name).LastTaskResult)"
}

function Stop-CatalogTask([int]$ServerId) {
    Disable-ScheduledTask -TaskName $name | Out-Null
    Stop-ScheduledTask -TaskName $name
    $until = [DateTime]::UtcNow.AddSeconds(45)
    while ((Get-CatalogInstance) -and [DateTime]::UtcNow -lt $until) {
        Start-Sleep -Milliseconds 250
    }
    if ((Get-ScheduledTask -TaskName $name).State -ne 'Disabled') {
        throw 'Task did not reach the disabled state.'
    }

    $method = 'Task Scheduler alone'
    if (Get-CatalogInstance) {
        # Ending the CMD host can leave its server running. Recheck the exact
        # listener and account before following the documented manual stop.
        if ((Confirm-CatalogListener) -ne $ServerId) {
            throw 'The remaining listener differs from the original server.'
        }
        $server = Get-Process -Id $ServerId -IncludeUserName
        if ($server.Path -ne $exe -or $server.UserName -ne $user) {
            throw 'The remaining process path or owner does not match the scheduled task.'
        }
        $method = 'manual stop of verified residual server after Task Scheduler End'
        Stop-Process -InputObject $server -Force
        $until = [DateTime]::UtcNow.AddSeconds(10)
        while ((Get-CatalogInstance) -and [DateTime]::UtcNow -lt $until) {
            Start-Sleep -Milliseconds 250
        }
    }
    if ((Get-CatalogInstance) -or (Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue)) {
        throw 'Shutdown left a process or listener.'
    }
    Write-Output "Verified shutdown of PID $ServerId on port $Port via $method."
}

# Echo the URL instead of opening a desktop browser. run.cmd uses the same probe.
$launcher = Join-Path $Folder 'run-scheduled.cmd'
$arguments = '/d /s /c "set "BROWSER=cmd.exe /d /c echo LAUNCH %s"& "{0}" > scheduled.txt 2>&1"' -f $launcher
$action = New-ScheduledTaskAction -Execute $env:ComSpec -Argument $arguments -WorkingDirectory $Folder
$user = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType S4U -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -ExecutionTimeLimit ([TimeSpan]::Zero)
Register-ScheduledTask -TaskName $name -Action $action -Principal $principal -Settings $settings | Out-Null
try {
    $first = Start-CatalogTask
    Start-ScheduledTask -TaskName $name
    Start-Sleep -Seconds 2
    if ((Confirm-CatalogListener) -ne $first) { throw 'Duplicate start replaced the original listener.' }
    Stop-CatalogTask $first
    Remove-Item -LiteralPath $output
    Enable-ScheduledTask -TaskName $name | Out-Null
    $second = Start-CatalogTask
    Stop-CatalogTask $second
    Write-Output "Verified scheduled PID $first, duplicate suppression, shutdown and restart PID $second."
} finally {
    try {
        Stop-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
        Get-CatalogInstance | Stop-Process -Force -ErrorAction SilentlyContinue
    } finally {
        Unregister-ScheduledTask -TaskName $name -Confirm:$false
    }
}
