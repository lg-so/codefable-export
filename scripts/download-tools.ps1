$ErrorActionPreference='Stop'
function Get-VerifiedTool($url,$file,$hash) {
    if (!(Test-Path $file)) { curl.exe -fsSL --retry 2 $url -o $file }
    if ((Get-FileHash $file).Hash -ne $hash) { throw "SHA256 divergente em $file" }
}
$tools='.tools/ffmpeg-9.1-essentials_build/bin'
Get-VerifiedTool https://github.com/yt-dlp/yt-dlp/releases/download/2026.12.12/yt-dlp.exe "$tools/yt-dlp.exe" 4ecf269cf8d492df9a1e5c8b52658a2b531bb18cb7739045229707fa3d8c76b6
Get-VerifiedTool https://github.com/denoland/deno/releases/download/v2.9.10/deno-x86_64-pc-windows-msvc.zip .tools/deno.zip a450f28de01bcad49005eb4a1963883e871c19a0a1f642292882e5d079f3482d
Expand-Archive .tools/deno.zip $tools -Force
