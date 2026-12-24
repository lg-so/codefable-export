$ErrorActionPreference='Stop'
Set-Location "$PSScriptRoot/.."
py -m pip install --target .tools uv==0.14.0
if ($LASTEXITCODE) { throw 'uv' }
if (!(Test-Path .venv)) { .tools/bin/uv.exe venv --python 3.12.16 }
.tools/bin/uv.exe pip install -r requirements.txt
if ($LASTEXITCODE) { throw 'Dependências' }
./scripts/tools.ps1
if (!(Test-Path "$env:LOCALAPPDATA/Programs/Inno Setup 6/ISCC.exe")) {
    winget install -e --id JRSoftware.InnoSetup --version 6.7.3 --scope user --source winget
    if ($LASTEXITCODE) { throw 'Inno Setup' }
}
