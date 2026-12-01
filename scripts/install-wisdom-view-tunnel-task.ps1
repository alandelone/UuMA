param(
    [string]$ProjectRoot = (Split-Path -Parent $PSScriptRoot),
    [string]$BackupDirectory = (Join-Path (Split-Path -Parent $PSScriptRoot) '.uuma-local/wisdom-view-task')
)

$ErrorActionPreference = 'Stop'
$taskName = 'UuMA Wisdom Document View'
$taskPath = '\'
$profile = Join-Path $ProjectRoot '.uuma-local/workstation-node-production-20261022/startup.json'
$configuration = Get-Content -LiteralPath $profile -Raw -Encoding UTF8 | ConvertFrom-Json
$service = $configuration.services.wisdom_view_tunnel
$sshArgs = @($service.argv | Select-Object -Skip 1)
$forwardIndex = [array]::IndexOf($sshArgs, '-L') + 1
if ($configuration.schema_version -ne 1 -or $service.module -ne 'ssh' -or
    $service.port -ne 8767 -or $forwardIndex -lt 1 -or
    $sshArgs[$forwardIndex] -ne '127.0.0.1:8767:127.0.0.1:8767' -or
    $sshArgs -notcontains 'BatchMode=yes' -or
    $sshArgs -notcontains 'StrictHostKeyChecking=yes' -or
    $sshArgs -notcontains 'ExitOnForwardFailure=yes') {
    throw 'The workstation profile does not define the expected Wisdom SSH tunnel.'
}
if ($sshArgs | Where-Object { $_ -match '[\s"]' }) {
    throw 'The Wisdom profile has an SSH argument that needs explicit Windows quoting.'
}

$task = Get-ScheduledTask -TaskName $taskName -TaskPath $taskPath
$conhost = Join-Path $env:SystemRoot 'System32\conhost.exe'
$ssh = (Get-Command ssh.exe -CommandType Application | Select-Object -First 1).Source
$arguments = '--headless "{0}" {1}' -f $ssh, ($sshArgs -join ' ')
$current = @($task.Actions)
if ($current.Count -ne 1) { throw 'Expected a single Wisdom Document View action.' }
$alreadyConfigured = $current[0].Execute -eq $conhost -and $current[0].Arguments -eq $arguments
$backup = $null
$changed = $false
try {
    if (-not $alreadyConfigured) {
        if ($task.State -ne 'Ready' -or $task.Settings.MultipleInstances -ne 'IgnoreNew') {
            throw 'The Wisdom Document View task must be idle with duplicate starts suppressed.'
        }
        if (Get-NetTCPConnection -LocalPort 8767 -State Listen -ErrorAction SilentlyContinue) {
            throw 'Port 8767 already has a listener. Verify its ownership before replacing the task action.'
        }
        New-Item -ItemType Directory -Path $BackupDirectory -Force | Out-Null
        $backup = Join-Path $BackupDirectory ('before-' + [datetime]::UtcNow.ToString('yyyyMMddTHHmmssfffZ') + '.xml')
        Export-ScheduledTask -TaskName $taskName -TaskPath $taskPath |
            Set-Content -LiteralPath $backup -Encoding Unicode
        $action = New-ScheduledTaskAction -Execute $conhost -Argument $arguments -WorkingDirectory $ProjectRoot
        Set-ScheduledTask -TaskName $taskName -TaskPath $taskPath -Action $action | Out-Null
        $changed = $true
    }
    if ($task.State -eq 'Ready') { Start-ScheduledTask -TaskName $taskName -TaskPath $taskPath }
    $deadline = [datetime]::UtcNow.AddSeconds(25)
    do {
        try {
            $health = Invoke-RestMethod -Uri 'http://127.0.0.1:8767/health' -TimeoutSec 2
            if ($health.status -eq 'ok' -and $health.service -eq 'wisdom-view') {
                [pscustomobject]@{ Task = $taskName; Health = $health.status; Backup = $backup }
                return
            }
        } catch {
            # The scheduled SSH process may still be connecting.
        }
        Start-Sleep -Milliseconds 400
    } while ([datetime]::UtcNow -lt $deadline)
    throw 'The scheduled Wisdom SSH tunnel did not become healthy.'
} catch {
    if ($changed) {
        $active = Get-ScheduledTask -TaskName $taskName -TaskPath $taskPath
        if ($active.Actions.Execute -eq $conhost -and $active.Actions.Arguments -eq $arguments) {
            if ($active.State -eq 'Running') { Stop-ScheduledTask -TaskName $taskName -TaskPath $taskPath }
            Set-ScheduledTask -TaskName $taskName -TaskPath $taskPath -Action $current[0] | Out-Null
        }
    }
    throw
}
