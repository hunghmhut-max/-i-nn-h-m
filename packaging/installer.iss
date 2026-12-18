; Inno Setup — tạo bộ cài VideoStudio-Setup.exe từ thư mục dist\VideoStudio
#define AppVer GetEnv("APP_VERSION")
#if AppVer == ""
  #define AppVer "1.0.0"
#endif

[Setup]
AppId={{8C1E7E4B-5C2A-4F7B-9E61-6A0C2B9D7A11}
AppName=VideoStudio Offline
AppVersion={#AppVer}
AppPublisher=VideoStudio
DefaultDirName={localappdata}\Programs\VideoStudio
DefaultGroupName=VideoStudio Offline
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=VideoStudio-Setup-{#AppVer}
SetupIconFile=..\videostudio\assets\icon.ico
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Tạo biểu tượng ngoài Desktop"; GroupDescription: "Biểu tượng:"

[Files]
Source: "..\dist\VideoStudio\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\VideoStudio Offline"; Filename: "{app}\VideoStudio.exe"
Name: "{autodesktop}\VideoStudio Offline"; Filename: "{app}\VideoStudio.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\VideoStudio.exe"; Description: "Mở VideoStudio ngay"; Flags: nowait postinstall skipifsilent
