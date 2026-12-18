; Script Inno Setup per SchemaCAD e Simulazione
; Compilare con Inno Setup 6 (iscc build_tools\installer.iss) dopo aver eseguito build.ps1

#define AppName "SchemaCAD e Simulazione"
#define AppVersion "1.6.0"
#define AppExe "SchemaCAD.exe"

[Setup]
AppId={{6B0E8C2A-4F1D-4C55-9A57-5C3D2E7A9B11}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Claudio Ferrero
AppCopyright=Copyright (c) 2026 Claudio Ferrero - MIT License
LicenseFile=..\LICENSE
DefaultDirName={autopf}\SchemaCAD
DefaultGroupName={#AppName}
UninstallDisplayIcon={app}\{#AppExe}
OutputDir=..\dist
OutputBaseFilename=SchemaCAD_Setup_{#AppVersion}
SetupIconFile=app.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ChangesAssociations=yes
; installazione anche senza diritti di amministratore (solo per l'utente corrente)
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "it"; MessagesFile: "compiler:Languages\Italian.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\dist\SchemaCAD\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
; licenze ben visibili nella cartella del programma
Source: "..\LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion
Source: "..\THIRD_PARTY_NOTICES.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\licenses\*"; DestDir: "{app}\licenses"; Flags: ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{group}\{cm:UninstallProgram,{#AppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Registry]
; associazione dei file .scs
Root: HKA; Subkey: "Software\Classes\.scs"; ValueType: string; ValueName: ""; ValueData: "SchemaCAD.Progetto"; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\SchemaCAD.Progetto"; ValueType: string; ValueName: ""; ValueData: "Progetto SchemaCAD"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\SchemaCAD.Progetto\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\{#AppExe},0"
Root: HKA; Subkey: "Software\Classes\SchemaCAD.Progetto\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#AppExe}"" ""%1"""

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent
