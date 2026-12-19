; Inno Setup script for the ARAM Oracle Windows installer.
; Built by .github/workflows/windows-installer.yml:
;   ISCC /DAppVersion=1.0.N packaging\installer.iss
; Per-user install (no admin prompt), so the app can write its caches.

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
AppId={{501DCD22-8446-4416-9DED-69A691FEF66B}
AppName=ARAM Oracle
AppVersion={#AppVersion}
AppPublisher=ARAM Oracle (unofficial, not endorsed by Riot Games)
AppPublisherURL=https://github.com/francisco-fuzeiro/aram-mayhem-overlay
DefaultDirName={localappdata}\Programs\ARAM Oracle
DefaultGroupName=ARAM Oracle
DisableProgramGroupPage=yes
DisableDirPage=no
UsePreviousAppDir=yes
PrivilegesRequired=lowest
OutputDir=..\dist-installer
OutputBaseFilename=ARAM-Oracle-v{#AppVersion}-setup
Compression=lzma2/max
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=force
RestartApplications=no
UninstallDisplayName=ARAM Oracle
UninstallDisplayIcon={app}\ARAM Oracle.exe
SetupIconFile=..\frontend\brand\aram-oracle.ico
WizardStyle=modern

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"

[InstallDelete]
; Code from an older version must not linger next to the new one.
Type: filesandordirs; Name: "{app}\_internal\backend"

[UninstallDelete]
; Cache written by v1.0.3-v1.0.5 inside the install folder (now in user data).
Type: filesandordirs; Name: "{app}\_internal\data\cache"

[Files]
Source: "..\dist\ARAM Oracle\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\dist-extra\tesseract\*"; DestDir: "{app}\tesseract"; Flags: ignoreversion recursesubdirs createallsubdirs
; Pinned PP-OCRv4 model (Apache-2.0, from rapidocr-onnxruntime 1.4.4; SHA-256 checked at build).
Source: "..\dist-extra\ppocrv4.onnx"; DestDir: "{localappdata}\ARAMOracle\models"; Flags: ignoreversion uninsneveruninstall

[Icons]
Name: "{autoprograms}\ARAM Oracle"; Filename: "{app}\ARAM Oracle.exe"
Name: "{autodesktop}\ARAM Oracle"; Filename: "{app}\ARAM Oracle.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\ARAM Oracle.exe"; Description: "Start ARAM Oracle"; Flags: nowait postinstall skipifsilent
; Silent installs come from the in-app updater: reopen the app afterwards.
Filename: "{app}\ARAM Oracle.exe"; Flags: nowait; Check: WizardSilent

[Code]
{ Field 17/12: the app was installed inside the Git checkout. Refuse any
  folder that is inside a Git repository (has .git in it or in a parent). }
function InsideGitRepo(Dir: String): Boolean;
var
  Current, Parent: String;
begin
  Result := False;
  Current := RemoveBackslashUnlessRoot(ExpandFileName(Dir));
  while Current <> '' do
  begin
    if DirExists(AddBackslash(Current) + '.git') or FileExists(AddBackslash(Current) + '.git') then
    begin
      Result := True;
      Exit;
    end;
    Parent := ExtractFileDir(Current);
    if (Parent = Current) then
      Exit;
    Current := Parent;
  end;
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if (CurPageID = wpSelectDir) and InsideGitRepo(WizardDirValue) then
  begin
    MsgBox('This folder is inside a Git repository (source code).' + #13#10 +
           'Choose another folder, for example D:\ARAM Oracle.', mbError, MB_OK);
    Result := False;
  end;
end;
