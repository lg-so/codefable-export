[Setup]
AppId=CodeFable.Export
AppName=CodeFable Export
AppVersion=1.0
AppPublisher=CodeFable
DefaultDirName={localappdata}\Programs\CodeFable Export
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir=..\release
OutputBaseFilename=CodeFable-Export-Setup-x64
SetupIconFile=..\build\mark.ico
UninstallDisplayIcon={app}\CodeFable-Export.exe
WizardStyle=modern
Compression=lzma2/fast
SolidCompression=yes
[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
[Files]
Source: "..\dist\CodeFable-Export\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{userprograms}\CodeFable Export"; Filename: "{app}\CodeFable-Export.exe"
[Run]
Filename: "{app}\CodeFable-Export.exe"; Description: "Abrir CodeFable Export"; Flags: nowait postinstall skipifsilent
