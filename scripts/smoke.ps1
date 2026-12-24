$ErrorActionPreference='Stop'
Set-Location "$PSScriptRoot/.."
$testDir=Join-Path $PWD "build/smoke-$([guid]::NewGuid().ToString('N'))"
New-Item -Type Directory $testDir | Out-Null
tar.exe -xf release/CodeFable-Export-Portable-x64.zip -C $testDir
if ($LASTEXITCODE) { throw 'ZIP inválido' }
$source=Join-Path $testDir 'fixture.mp4'
& "$testDir/CodeFable-Export/bin/ffmpeg.exe" -v error -f lavfi -i testsrc2=s=320x180:d=2 -f lavfi -i anullsrc=d=2 -c:v libx264 -c:a aac $source
if ($LASTEXITCODE) { throw 'Falha na criação de mídia de teste' }
$oldPath=$env:Path
try {
    $env:Path="$env:WINDIR\System32;$env:WINDIR"
    foreach ($dir in "$PWD/dist","$testDir") {
        $exe=Join-Path $dir 'CodeFable-Export/CodeFable-Export.exe'
        $p=Start-Process -FilePath $exe -ArgumentList ('--verify "{0}"' -f $source) -WorkingDirectory $testDir -WindowStyle Hidden -PassThru
        if (!$p.WaitForExit(90000)) { throw "Tempo excedido em $exe" }
        if ($p.ExitCode -ne 0) { throw "Falha $($p.ExitCode) em $exe" }
        Write-Output "Exportação MP4 validada por ffprobe em $exe"
    }
} finally { $env:Path=$oldPath }
Get-Content release/SHA256SUMS.txt
