$ErrorActionPreference='Stop'
Set-Location "$PSScriptRoot/.."
New-Item -Force -ItemType Directory build,release | Out-Null
$ff='.tools/ffmpeg-9.1-essentials_build'
if ((Get-FileHash "$ff/bin/ffmpeg.exe").Hash -ne 'ED8F66CB877087A96F5BBB40A2944F0E764F2AD8870D5CB647360D912E62BC07' -or
    (Get-FileHash "$ff/bin/ffprobe.exe").Hash -ne 'DF0199F606FAA88E9AD192732A7C3987ACFB647663534C297772E17730611A08') {throw 'FFmpeg/ffprobe divergente'}
if ((Get-FileHash "$ff/bin/yt-dlp.exe").Hash -ne '4ecf269cf8d492df9a1e5c8b52658a2b531bb18cb7739045229707fa3d8c76b6' -or
    (Get-FileHash "$ff/bin/deno.exe").Hash -ne '428008EA031E5DE664A50D321E1F628BDE45D6D40D333E861868B1AF412340B2') {throw 'Ferramentas de download divergentes'}
.venv/Scripts/python scripts/icon.py
if ($LASTEXITCODE) { throw 'Ícone' }
.venv/Scripts/python -m PyInstaller --noconfirm --log-level WARN --onedir --windowed --name CodeFable-Export --version-file scripts/version.txt --icon build/mark.ico --add-data 'assets;assets' src/main.py
if ($LASTEXITCODE) { throw 'PyInstaller' }
$out='dist/CodeFable-Export'
New-Item -ItemType Directory -Force "$out/bin","$out/licenses" | Out-Null
Copy-Item "$ff/bin/yt-dlp.exe","$ff/bin/deno.exe","$ff/bin/ffmpeg.exe","$ff/bin/ffprobe.exe" "$out/bin"
Copy-Item "$ff/LICENSE" "$out/licenses/GPL-3.0.txt"
Copy-Item "$ff/README.txt" "$out/licenses/FFmpeg.txt"
Copy-Item docs/DENO-LICENSE.txt,docs/YTDLP-LICENSE.txt,docs/LGPL-3.0.txt,docs/THIRD_PARTY.md "$out/licenses"
$pythonHome=.venv/Scripts/python -c "import sys;print(sys.base_prefix)"
Copy-Item "$pythonHome/LICENSE.txt" "$out/licenses/Python.txt"
Copy-Item README.md "$out"
& "$env:LOCALAPPDATA/Programs/Inno Setup 6/ISCC.exe" /Qp scripts/installer.iss
if ($LASTEXITCODE) { throw 'Inno Setup' }
tar.exe -a -cf release/CodeFable-Export-Portable-x64.zip -C dist CodeFable-Export
if ($LASTEXITCODE) { throw 'ZIP' }
Get-FileHash release/CodeFable-Export-Setup-x64.exe,release/CodeFable-Export-Portable-x64.zip,"$out/CodeFable-Export.exe" | ForEach-Object { "$($_.Hash)  $(Split-Path $_.Path -Leaf)" } | Set-Content release/SHA256SUMS.txt -Encoding ascii
