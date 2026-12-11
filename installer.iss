; Installer Windows di Nova Picture (Inno Setup)
#define Versione GetEnv("NP_VERSIONE")
[Setup]
AppId={{B6C4E2A1-6F1D-4C7B-9C55-8E2A3F0D9A11}
AppName=Nova Picture
AppVersion={#Versione}
AppPublisher=Nova Project Agency
AppPublisherURL=https://www.novaprojectagency.it
DefaultDirName={autopf}\Nova Picture
DefaultGroupName=Nova Picture
OutputDir=output
OutputBaseFilename=Nova-Picture-{#Versione}-Windows-setup
SetupIconFile=icone\icona.ico
UninstallDisplayIcon={app}\Nova Picture.exe
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequiredOverridesAllowed=dialog

[Languages]
Name: "it"; MessagesFile: "compiler:Languages\Italian.isl"

[Tasks]
Name: "desktop"; Description: "Crea un'icona sul desktop"; GroupDescription: "Icone:"

[Files]
Source: "dist\Nova Picture\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\Nova Picture"; Filename: "{app}\Nova Picture.exe"
Name: "{autodesktop}\Nova Picture"; Filename: "{app}\Nova Picture.exe"; Tasks: desktop

[Run]
Filename: "{app}\Nova Picture.exe"; Description: "Avvia Nova Picture"; Flags: nowait postinstall skipifsilent
