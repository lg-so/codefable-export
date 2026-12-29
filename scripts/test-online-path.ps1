$ErrorActionPreference='Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
$csc="$env:SystemRoot\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
& $csc /nologo /target:exe /reference:System.Windows.Forms.dll /reference:System.IO.Compression.dll /main:OnlinePathTest /out:build\online-path-test.exe scripts\online-setup.cs scripts\test-online-path.cs
if ($LASTEXITCODE -ne 0) { throw 'Test compilation failed' }
& .\build\online-path-test.exe
if ($LASTEXITCODE -ne 0) { throw 'Path test failed' }
