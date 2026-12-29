$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
if (!(Test-Path -LiteralPath "$root/online-distribution.txt")) {throw 'Invalid installation'}
$programs=[Environment]::GetFolderPath('Programs')
$ws=New-Object -ComObject WScript.Shell
$link=$ws.CreateShortcut((Join-Path $programs 'CodeFable Export (Online).lnk'))
$link.TargetPath="$env:SystemRoot/System32/WindowsPowerShell/v1.0/powershell.exe"
$link.Arguments='-NoProfile -ExecutionPolicy Bypass -File "' + "$root/scripts/start-online.ps1" + '"'
$link.WorkingDirectory=$root
$link.IconLocation="$root/codefable.ico"
$link.Save()
$key='HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\CodeFable.Export.Online'
New-Item -Path $key -Force | Out-Null
New-ItemProperty -Path $key -Name DisplayName -Value 'CodeFable Export (Online)' -Force | Out-Null
New-ItemProperty -Path $key -Name DisplayVersion -Value '1.0' -Force | Out-Null
New-ItemProperty -Path $key -Name Publisher -Value 'CodeFable' -Force | Out-Null
New-ItemProperty -Path $key -Name InstallLocation -Value $root -Force | Out-Null
New-ItemProperty -Path $key -Name DisplayIcon -Value "$root/codefable.ico" -Force | Out-Null
New-ItemProperty -Path $key -Name UninstallString -Value ('"'+"$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe"+'" -NoProfile -ExecutionPolicy Bypass -File "'+"$root\scripts\uninstall-online.ps1"+'"') -Force | Out-Null
