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
$user = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name

function Get-CatalogInstance {
    Get-Process -Name Katalogos -ErrorAction SilentlyContinue | Where-Object Path -eq $exe
}

function Confirm-CatalogListener {
    $servers = @(Get-CatalogInstance)
    $socket = Get-NetTCPConnection -LocalPort $Port -LocalAddress 127.0.0.1 -State Listen
    if ($servers.Count -ne 1 -or $servers[0].Id -ne $socket.OwningProcess) {
        throw 'Expected a single listener owned by the extracted server.'
    }
    $server = Get-Process -Id $servers[0].Id -IncludeUserName
    if ($server.Path -ne $exe -or $server.UserName -ne $user -or
        (Get-ScheduledTask -TaskName $name).State -ne 'Running') {
        throw 'Expected the running task to serve under its configured account and executable.'
    }
    $page = Invoke-WebRequest -Uri $url -TimeoutSec 5
    if (!$page.Content.Contains($marker)) { throw 'Scheduled launcher opened the wrong catalog.' }
    return $servers[0].Id
}

function Start-CatalogTask {
    Start-ScheduledTask -TaskName $name
    $until = [DateTime]::UtcNow.AddSeconds(35)
    while ([DateTime]::UtcNow -lt $until) {
        if ((Get-ScheduledTask -TaskName $name).State -eq 'Running' -and
            (Get-NetTCPConnection -LocalPort $Port -LocalAddress 127.0.0.1 -State Listen -ErrorAction SilentlyContinue)) {
            return (Confirm-CatalogListener)
        }
        Start-Sleep -Milliseconds 250
    }
    throw "Scheduled launch failed. Task result $((Get-ScheduledTaskInfo -TaskName $name).LastTaskResult)"
}

function Stop-CatalogTask([int]$ServerId) {
    Disable-ScheduledTask -TaskName $name | Out-Null
    Stop-ScheduledTask -TaskName $name
    $until = [DateTime]::UtcNow.AddSeconds(45)
    while ([DateTime]::UtcNow -lt $until) {
        if ((Get-ScheduledTask -TaskName $name).State -eq 'Disabled' -and
            !(Get-Process -Id $ServerId -ErrorAction SilentlyContinue)) {
            break
        }
        Start-Sleep -Milliseconds 250
    }
    if ((Get-ScheduledTask -TaskName $name).State -ne 'Disabled') {
        throw 'Task did not reach the disabled state.'
    }

    if ((Get-Process -Id $ServerId -ErrorAction SilentlyContinue) -or (Get-CatalogInstance) -or
        (Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue)) {
        throw "Task Scheduler failed to stop PID $ServerId or release port $Port."
    }
    Write-Output "Verified shutdown of PID $ServerId on port $Port via Task Scheduler alone."
}

# Scheduler must own the server process directly. Ending a CMD host can leave its child running.
$action = New-ScheduledTaskAction -Execute $exe -Argument '--scheduled' -WorkingDirectory $Folder
$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType S4U -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -ExecutionTimeLimit ([TimeSpan]::Zero)
Register-ScheduledTask -TaskName $name -Action $action -Principal $principal -Settings $settings | Out-Null
try {
    $first = Start-CatalogTask
    Start-ScheduledTask -TaskName $name
    Start-Sleep -Seconds 2
    if ((Confirm-CatalogListener) -ne $first) { throw 'Duplicate start replaced the original listener.' }
    Stop-CatalogTask $first
    Enable-ScheduledTask -TaskName $name | Out-Null
    $second = Start-CatalogTask
    Stop-CatalogTask $second
    Write-Output "Verified scheduled PID $first, duplicate suppression, shutdown and restart PID $second."
} catch {
    # Emergency cleanup only after a failed assertion. Never credit this as a successful stop.
    Stop-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
    Get-CatalogInstance | Stop-Process -Force -ErrorAction SilentlyContinue
    throw
} finally {
    Unregister-ScheduledTask -TaskName $name -Confirm:$false
}
