#define AppVersion "2.2.0"
#define AppName "SkyHydrate"

[Setup]
AppId={{E45B6D36-47F0-4C86-A28E-544388313966}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=SkyHydrate
DefaultDirName={localappdata}\Programs\SkyHydrate
DefaultGroupName=SkyHydrate
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir=..\installer-output
OutputBaseFilename=SkyHydrate-Setup-{#AppVersion}-x64
SetupIconFile=..\assets\skyhydrate.ico
UninstallDisplayIcon={app}\SkyHydrate.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
DisableProgramGroupPage=yes
CloseApplications=yes
RestartApplications=no
UsePreviousAppDir=yes

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"

[Files]
Source: "..\dist\SkyHydrate\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{userprograms}\SkyHydrate\SkyHydrate"; Filename: "{app}\SkyHydrate.exe"; WorkingDir: "{app}"
Name: "{userdesktop}\SkyHydrate"; Filename: "{app}\SkyHydrate.exe"; WorkingDir: "{app}"; Tasks: desktopicon
Name: "{userprograms}\SkyHydrate\Hydration data"; Filename: "{localappdata}\SkyHydrate"

[Registry]
; Preserve an existing opt-in, updating source/old-install paths to the installed EXE.
; A new installation is NOT opted in. Enable it in the application's Settings.
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "SkyHydrate"; ValueData: """{app}\SkyHydrate.exe"""; Check: StartupWasEnabled

[Run]
Filename: "{app}\SkyHydrate.exe"; Description: "Launch SkyHydrate"; Flags: nowait postinstall skipifsilent

[Code]
function StartupWasEnabled: Boolean;
var Existing: String;
begin
  Result := RegQueryStringValue(HKCU,
    'Software\Microsoft\Windows\CurrentVersion\Run', 'SkyHydrate', Existing);
  if Result then Result := Length(Trim(Existing)) > 0;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var Existing: String;
begin
  if CurUninstallStep = usUninstall then begin
    if RegQueryStringValue(HKCU,
      'Software\Microsoft\Windows\CurrentVersion\Run', 'SkyHydrate', Existing) then begin
      if CompareText(Existing, '"' + ExpandConstant('{app}\SkyHydrate.exe') + '"') = 0 then
        RegDeleteValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'SkyHydrate');
    end;
  end;
end;
// Hydration data and user settings are deliberately preserved on uninstall.
