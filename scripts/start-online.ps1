$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$marker="$root/.tools/online-ready.txt"
$ready=(Test-Path -LiteralPath $marker) -and (Test-Path -LiteralPath "$root/.venv/Scripts/pythonw.exe")
if ($ready) { $ready=([IO.File]::ReadAllText($marker) -eq $root) }
if (!$ready) {
    & "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "$PSScriptRoot/install-online.ps1"
    if ($LASTEXITCODE -ne 0) { throw 'Installation failed. Retry with an internet connection.' }
}
Start-Process -FilePath "$root/.venv/Scripts/pythonw.exe" -ArgumentList ('"{0}"' -f "$root/src/main.py") -WorkingDirectory $root
