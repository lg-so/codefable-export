$ErrorActionPreference='Stop'
New-Item -Force -ItemType Directory .tools | Out-Null
if (!(Test-Path .tools/ff.zip)) { curl.exe -fsSL --retry 2 https://github.com/GyanD/codexffmpeg/releases/download/9.1/ffmpeg-9.1-essentials_build.zip -o .tools/ff.zip }
if ((Get-FileHash .tools/ff.zip).Hash -ne 'b9bbbb3acece000cbeec994f856649354e52c773807841e78908374b24d658fd') { throw "SHA256 inválido" }
Expand-Archive .tools/ff.zip .tools -Force

./scripts/download-tools.ps1
