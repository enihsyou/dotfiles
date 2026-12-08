$ErrorActionPreference = 'Stop'

$command = '"{0}\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "{1}\renew-certificate.ps1"' -f $env:SystemRoot, $PSScriptRoot
& schtasks.exe /Create /TN 'aria2 certificate renewal' /TR $command /SC MONTHLY /D 1 /ST '10:00' /RU "$env:USERDOMAIN\$env:USERNAME" /IT /RL LIMITED /F
if ($LASTEXITCODE -ne 0) { throw 'Could not register the certificate task.' }

$scheduler = New-Object -ComObject Schedule.Service
$scheduler.Connect()
$folder = $scheduler.GetFolder('\')
$definition = $folder.GetTask('aria2 certificate renewal').Definition
$definition.Triggers.Item(1).DaysOfMonth = 1 -bor (1 -shl 14)
$definition.Settings.StartWhenAvailable = $true
$definition.Settings.DisallowStartIfOnBatteries = $false
$definition.Settings.StopIfGoingOnBatteries = $false
$definition.Settings.ExecutionTimeLimit = 'PT30M'
$folder.RegisterTaskDefinition('aria2 certificate renewal', $definition, 6, $null, $null, 3) | Out-Null
