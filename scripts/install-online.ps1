$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
if (!(Test-Path -LiteralPath "$root/online-distribution.txt")) { throw 'Use the extracted online distribution.' }
. "$PSScriptRoot/online-common.ps1"
$marker="$root/.tools/online-ready.txt"
$tmp=Join-Path ([IO.Path]::GetTempPath()) ("CodeFable-Online-"+[guid]::NewGuid().ToString("N"))
try {
    if (Test-Path -LiteralPath $marker) { Remove-Item -LiteralPath $marker -Force }
    New-Item -ItemType Directory -Force $tmp,"$root/.tools","$root/.tools/uv" | Out-Null
    # Pin the official installer archives; verify before extraction or execution.
    Get-VerifiedAsset 'https://github.com/astral-sh/uv/releases/download/0.14.0/uv-x86_64-pc-windows-msvc.zip' "$tmp/uv.zip" '4599e5fcab7f4eb1c1524c2ead0a95f825971b5d32015cdc22477193b4b7e27f'
    Expand-Archive -LiteralPath "$tmp/uv.zip" -DestinationPath "$root/.tools/uv" -Force
    $uv=(Get-ChildItem -LiteralPath "$root/.tools/uv" -Filter uv.exe -Recurse -File | Select-Object -First 1).FullName
    if (!$uv) { throw 'uv.exe missing from verified archive' }
    Get-ChildItem Env: | Where-Object Name -like 'UV_*' | ForEach-Object { Remove-Item "Env:$($_.Name)" }
    $env:UV_PYTHON_INSTALL_DIR="$root/.tools/python"
    $env:UV_CACHE_DIR="$tmp/uv-cache"
    $env:UV_NO_CONFIG='true'
    $env:UV_NO_PROGRESS='true'
    $env:UV_NO_MODIFY_PATH='true'
    $env:UV_LINK_MODE='copy'
    Write-Host 'Installing private Python and Qt runtime...'
    & $uv venv --no-config --no-project --managed-python --python 3.12.16 --clear "$root/.venv"
    if ($LASTEXITCODE -ne 0) { throw 'Python setup failed' }
    & $uv pip install --no-config --no-deps --only-binary ':all:' --require-hashes --index-url 'https://pypi.org/simple' --python "$root/.venv/Scripts/python.exe" -r "$PSScriptRoot/requirements-online.txt"
    if ($LASTEXITCODE -ne 0) { throw 'Qt setup failed' }
    Get-VerifiedAsset 'https://github.com/GyanD/codexffmpeg/releases/download/9.1/ffmpeg-9.1-essentials_build.zip' "$tmp/ff.zip" 'b9bbbb3acece000cbeec994f856649354e52c773807841e78908374b24d658fd'
    Expand-Archive -LiteralPath "$tmp/ff.zip" -DestinationPath "$root/.tools" -Force
    $bin="$root/.tools/ffmpeg-9.1-essentials_build/bin"
    Assert-VerifiedHash "$bin/ffmpeg.exe" 'ED8F66CB877087A96F5BBB40A2944F0E764F2AD8870D5CB647360D912E62BC07'
    Assert-VerifiedHash "$bin/ffprobe.exe" 'DF0199F606FAA88E9AD192732A7C3987ACFB647663534C297772E17730611A08'
    Get-VerifiedAsset 'https://github.com/yt-dlp/yt-dlp/releases/download/2026.12.12/yt-dlp.exe' "$bin/yt-dlp.exe" '4ecf269cf8d492df9a1e5c8b52658a2b531bb18cb7739045229707fa3d8c76b6'
    Get-VerifiedAsset 'https://github.com/denoland/deno/releases/download/v2.9.10/deno-x86_64-pc-windows-msvc.zip' "$tmp/deno.zip" 'a450f28de01bcad49005eb4a1963883e871c19a0a1f642292882e5d079f3482d'
    Expand-Archive -LiteralPath "$tmp/deno.zip" -DestinationPath $bin -Force
    Assert-VerifiedHash "$bin/deno.exe" '428008EA031E5DE664A50D321E1F628BDE45D6D40D333E861868B1AF412340B2'
    & "$root/.venv/Scripts/python.exe" -I -c "import PySide6.QtCore, PySide6.QtWidgets, PySide6.QtSvg; print(PySide6.QtCore.qVersion())"
    if ($LASTEXITCODE -ne 0) { throw 'Runtime validation failed' }
    & "$bin/ffmpeg.exe" -version | Select-Object -First 1
    if ($LASTEXITCODE -ne 0) { throw 'FFmpeg validation failed' }
    [IO.File]::WriteAllText($marker,$root,[Text.Encoding]::UTF8)
    Write-Host 'CodeFable Export ready.'
} catch {
    Write-Host "Installation failed: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
} finally {
    if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Recurse -Force -ErrorAction SilentlyContinue }
}
