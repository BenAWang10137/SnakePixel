[Setup]
AppId={{9E4F6F35-5D2A-4C06-8A74-CE16F09A2FE2}
AppName=像素贪吃蛇竞技场
AppVersion=1.1.0
AppPublisher=Lele 与 Ben
DefaultDirName={autopf}\PixelSnakeArena
DefaultGroupName=像素贪吃蛇竞技场
OutputDir=output
OutputBaseFilename=PixelSnake-Setup
Compression=lzma
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "chinesesimp"; MessagesFile: "compiler:Languages\ChineseSimplified.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\dist\PixelSnake\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{group}\像素贪吃蛇竞技场"; Filename: "{app}\PixelSnake.exe"
Name: "{group}\卸载 像素贪吃蛇竞技场"; Filename: "{uninstallexe}"
Name: "{autodesktop}\像素贪吃蛇竞技场"; Filename: "{app}\PixelSnake.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\PixelSnake.exe"; Description: "{cm:LaunchProgram,像素贪吃蛇竞技场}"; Flags: nowait postinstall skipifsilent