; Inno Setup Script for Smart Task Dashboard
; Requires: https://jrsoftware.org/isinfo.php
; First build the EXE with Build_EXE.bat, then compile this script.

#define MyAppName "Smart Task Dashboard"
#define MyAppNameSi "කාර්යාල දෛනික සහ අනාගත කාර්ය Dashboard"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Smart Task Dashboard"
#define MyAppExeName "SmartTaskDashboard.exe"

[Setup]
AppId={{A8F3C2E1-9B47-4D6A-8E21-F5C9A0B3D7E2}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\SmartTaskDashboard
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=output
OutputBaseFilename=SmartTaskDashboard_Setup_{#MyAppVersion}
Compression=lzma
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
ArchitecturesAllowed=x86 x64
ArchitecturesInstallIn64BitMode=x64

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; Place the built EXE next to this .iss file or adjust path
Source: "dist\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{localappdata}\SmartTaskDashboard"
; Note: User data in %APPDATA%\SmartTaskDashboard is intentionally left intact
