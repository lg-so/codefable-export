$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
if (!(Test-Path -LiteralPath "$root/online-distribution.txt")) {throw 'Invalid installation'}
Add-Type -AssemblyName System.Windows.Forms
$answer=[Windows.Forms.MessageBox]::Show('Desinstalar CodeFable Export? Suas midias e dados pessoais fora da pasta do aplicativo serao preservados. Feche o aplicativo antes.','CodeFable Export',[Windows.Forms.MessageBoxButtons]::OKCancel)
if ($answer -ne [Windows.Forms.DialogResult]::OK) {exit 0}
Set-Location -LiteralPath $env:TEMP
foreach($name in @('.venv','.tools','src','assets','docs','codefable.ico','CodeFable-Export.cmd','README.md','online-distribution.txt','scripts')) {
    $p=Join-Path $root $name
    if(Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Recurse -Force }
}
$link=Join-Path ([Environment]::GetFolderPath('Programs')) 'CodeFable Export (Online).lnk'
if(Test-Path -LiteralPath $link){Remove-Item -LiteralPath $link -Force}
$key='HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\CodeFable.Export.Online'
if(Test-Path -LiteralPath $key){Remove-Item -LiteralPath $key -Force}
if(!(Get-ChildItem -LiteralPath $root -Force)){Remove-Item -LiteralPath $root -Force}
[Windows.Forms.MessageBox]::Show('CodeFable Export desinstalado.','CodeFable Export') | Out-Null
