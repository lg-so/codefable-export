$ErrorActionPreference='Stop'
Set-Location "$PSScriptRoot/.."
$stage=Join-Path (Get-Location).Path 'build/online-stage'
if (Test-Path -LiteralPath $stage) { Remove-Item -LiteralPath $stage -Recurse -Force }
New-Item -ItemType Directory -Force $stage,"$stage/scripts","$stage/docs",release | Out-Null
# Only tracked application sources/assets, no local runtime, data, or third-party binaries.
git ls-files -- src assets | ForEach-Object {
    $destination=Join-Path $stage $_
    New-Item -ItemType Directory -Force (Split-Path -Parent $destination) | Out-Null
    Copy-Item -LiteralPath $_ -Destination $destination
}
Copy-Item scripts/online-common.ps1,scripts/install-online.ps1,scripts/start-online.ps1,scripts/requirements-online.txt,scripts/register-online.ps1,scripts/uninstall-online.ps1 "$stage/scripts"
Copy-Item docs/THIRD_PARTY.md,docs/DENO-LICENSE.txt,docs/YTDLP-LICENSE.txt,docs/LGPL-3.0.txt "$stage/docs"
Copy-Item README.md "$stage/README.md"
Copy-Item scripts/CodeFable-Export.cmd "$stage/CodeFable-Export.cmd"
& .venv/Scripts/python.exe scripts/icon.py
if ($LASTEXITCODE -ne 0) { throw 'Icon generation failed' }
Copy-Item build/mark.ico "$stage/codefable.ico"
Set-Content -LiteralPath "$stage/online-distribution.txt" -Value 'CodeFable Export online distribution 1.0' -Encoding ASCII
if (Get-ChildItem -LiteralPath $stage -Recurse -File | Where-Object Extension -in '.exe','.dll','.pyd','.whl','.zip') {throw 'Third-party binary found in distribution stage'}
tar.exe -a -cf release/CodeFable-Export-Online-Portable-x64.zip -C $stage .
if ($LASTEXITCODE -ne 0) { throw 'Portable ZIP failed' }
$csc="$env:SystemRoot/Microsoft.NET/Framework64/v4.0.30319/csc.exe"
& $csc /nologo /target:exe /platform:x64 /reference:System.Windows.Forms.dll /reference:System.IO.Compression.dll /win32icon:build\mark.ico /resource:release\CodeFable-Export-Online-Portable-x64.zip,CodeFablePayload /out:release\CodeFable-Export-Online-Setup-x64.exe scripts\online-setup.cs
if ($LASTEXITCODE -ne 0) { throw 'Online setup compilation failed' }
Get-FileHash release/CodeFable-Export-Online-Setup-x64.exe,release/CodeFable-Export-Online-Portable-x64.zip | ForEach-Object { "$($_.Hash)  $(Split-Path $_.Path -Leaf)" } | Set-Content release/SHA256SUMS-ONLINE.txt -Encoding ascii
