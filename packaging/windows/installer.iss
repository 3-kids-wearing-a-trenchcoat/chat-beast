; The Windows installer (ADRs 0044 and 0045), for Inno Setup 6. tools/build_windows.py runs it.

#define Name "Chat Beast"
#define Exe "ChatBeast.exe"
#define Address "https://github.com/3-kids-wearing-a-trenchcoat/chat-beast"
; The program reads the chosen folder from here (windows.py).
#define Key "Software\Chat Beast"

[Setup]
; This id makes a newer version replace an older one, so it must never change.
AppId={{7A0C2C0B-5B0F-4E55-9C0E-5D8A6C1E3B42}
AppName={#Name}
AppVersion={#Version}
AppPublisher={#Name}
AppPublisherURL={#Address}
AppSupportURL={#Address}/issues
AppUpdatesURL={#Address}/releases
; Installed for this user only, which needs no administrator.
PrivilegesRequired=lowest
DefaultDirName={autopf}\{#Name}
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableWelcomePage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; The program holds this while it runs (windows.py). The streamer closes it, as it could be live.
AppMutex=ChatBeastIsRunning
CloseApplications=no
OutputBaseFilename=ChatBeastSetup-{#Version}
SetupIconFile=..\..\src\chat_beast\icon.ico
UninstallDisplayIcon={app}\{#Exe}
UninstallDisplayName={#Name}
WizardStyle=modern
Compression=lzma2/max
SolidCompression=yes

[Messages]
ConfirmUninstall=Do you want to uninstall %1?%n%nYour beast stays on this computer, unless you choose in the next step to delete it too.
SetupAppRunningError=Chat Beast is running, so it can't be replaced right now.%n%nQuit it first: right-click its icon next to the clock (it may be behind the small arrow), or use the Setup tab of its admin page. Then click OK to continue, or Cancel to update later.
UninstallAppRunningError=Chat Beast is running, so it can't be uninstalled right now.%n%nQuit it first: right-click its icon next to the clock (it may be behind the small arrow), or use the Setup tab of its admin page. Then click OK to continue.

[Tasks]
Name: desktopicon; Description: "{cm:CreateDesktopIcon}"; Flags: unchecked

[InstallDelete]
; Files that an older version had and this one doesn't would otherwise stay.
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "{#Program}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#Name}"; Filename: "{app}\{#Exe}"
Name: "{autodesktop}\{#Name}"; Filename: "{app}\{#Exe}"; Tasks: desktopicon

[Registry]
; It stays when uninstalling, unless the beast is deleted too, so that reinstalling finds the beast.
Root: HKCU; Subkey: "{#Key}"; ValueType: string; ValueName: "Folder"; ValueData: "{code:ChosenFolder}"

[Run]
Filename: "{app}\{#Exe}"; Description: "{cm:LaunchProgram,{#Name}}"; Flags: nowait postinstall skipifsilent

[Code]
var
  FolderPage: TInputDirWizardPage;
  DeleteBeast: Boolean;

function ChosenFolder(Param: String): String;
begin
  Result := RemoveBackslashUnlessRoot(Trim(FolderPage.Values[0]));
end;

function HasBeast(Folder: String): Boolean;
begin
  Result := FileExists(AddBackslash(Folder) + 'beast\beast.json');
end;

procedure InitializeWizard;
var
  Before, Moved: String;
begin
  FolderPage := CreateInputDirPage(wpSelectDir, 'Where should your beast be saved?',
    'Its moods, images and settings go into this folder.',
    'It stays there when you update Chat Beast. If the folder already has a beast, that one is used.' + #13#10#13#10 +
    'To choose another folder, click Browse. Otherwise, click Next.', False, '{#Name}');
  FolderPage.Add('');
  if not RegQueryStringValue(HKCU, '{#Key}', 'Folder', Before) or (Before = '') then
    Before := ExpandConstant('{userdocs}\{#Name}');
  // Windows moves the documents when OneDrive's backup is turned on (installed.py).
  Moved := AddBackslash(ExpandConstant('{userdocs}')) + ExtractFileName(Before);
  if not DirExists(Before) and HasBeast(Moved) then
    Before := Moved;
  // /SavedIn="..." chooses the folder when installing without the wizard.
  FolderPage.Values[0] := ExpandConstant('{param:SavedIn|' + Before + '}');
end;

function FolderIsEmpty(Folder: String): Boolean;
var
  Found: TFindRec;
begin
  Result := True;
  if FindFirst(AddBackslash(Folder) + '*', Found) then
  try
    repeat
      if (Found.Name <> '.') and (Found.Name <> '..') then
        Result := False;
    until not Result or not FindNext(Found);
  finally
    FindClose(Found);
  end;
end;

// Why this folder can't be used, or nothing if it can.
function FolderProblem(Folder: String): String;
var
  Test: String;
begin
  Result := '';
  Test := AddBackslash(Folder) + 'chat-beast-test.tmp';
  if Pos(AddBackslash(Lowercase(ExpandConstant('{app}'))), AddBackslash(Lowercase(Folder))) = 1 then
    Result := 'Chat Beast itself is installed in this folder, and updating it would delete your beast. Choose another folder.'
  else if DirExists(AddBackslash(Folder) + 'beast') and not HasBeast(Folder)
      and not FolderIsEmpty(AddBackslash(Folder) + 'beast') then
    Result := 'This folder already contains a folder named "beast" with something else in it. Choose another folder.'
  else if not ForceDirectories(Folder) or not SaveStringToFile(Test, '', False) then
    Result := 'Nothing can be saved in this folder. Choose another one.'
  else
    DeleteFile(Test);
end;

function NextButtonClick(CurPageID: Integer): Boolean;
var
  Problem: String;
begin
  Result := True;
  if CurPageID = FolderPage.ID then
  begin
    Problem := FolderProblem(ChosenFolder(''));
    if Problem <> '' then
    begin
      SuppressibleMsgBox(Problem, mbError, MB_OK, IDOK);
      Result := False;
    end;
  end;
end;

// Also checks the folder when installing without the wizard.
function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := FolderProblem(ChosenFolder(''));
end;

function UpdateReadyMemo(Space, NewLine, MemoUserInfoInfo, MemoDirInfo, MemoTypeInfo,
  MemoComponentsInfo, MemoGroupInfo, MemoTasksInfo: String): String;
begin
  Result := 'Your beast is saved in:' + NewLine + Space + ChosenFolder('');
  if HasBeast(ChosenFolder('')) then
    Result := Result + NewLine + Space + '(The beast that''s already there is used.)';
  if MemoTasksInfo <> '' then
    Result := Result + NewLine + NewLine + MemoTasksInfo;
end;

function SavedFolder: String;
begin
  if not RegQueryStringValue(HKCU, '{#Key}', 'Folder', Result) then
    Result := '';
end;

// Asks whether to delete the beast too, which is off at first.
function AskToDeleteBeast(Folder: String): Boolean;
var
  Form: TSetupForm;
  Text: TNewStaticText;
  Option: TNewCheckBox;
  Button: TNewButton;
begin
  Form := CreateCustomForm(ScaleX(440), ScaleY(170), False, True);
  try
    Form.Caption := 'Uninstall {#Name}';

    Text := TNewStaticText.Create(Form);
    Text.Parent := Form;
    Text.SetBounds(ScaleX(16), ScaleY(16), Form.ClientWidth - ScaleX(32), ScaleY(70));
    Text.AutoSize := False;
    Text.WordWrap := True;
    Text.Caption := 'Your beast is saved in this folder, and stays there in case you install {#Name} again:'
      + #13#10#13#10 + Folder;

    Option := TNewCheckBox.Create(Form);
    Option.Parent := Form;
    Option.SetBounds(ScaleX(16), ScaleY(92), Form.ClientWidth - ScaleX(32), ScaleY(20));
    Option.Caption := 'Also delete my beast, with its images, settings and backups';
    Option.Checked := False;

    Button := TNewButton.Create(Form);
    Button.Parent := Form;
    Button.SetBounds(Form.ClientWidth - ScaleX(116), ScaleY(128), ScaleX(100), ScaleY(26));
    Button.Caption := 'Uninstall';
    Button.ModalResult := mrOk;
    Button.Default := True;

    Form.ActiveControl := Button;
    Result := (Form.ShowModal = mrOk) and Option.Checked;
  finally
    Form.Free;
  end;
end;

// Only what Chat Beast saved: the streamer can have put other files into these folders.
procedure DeleteSavedFiles(Folder: String);
var
  Beast: String;
begin
  Beast := AddBackslash(Folder) + 'beast';
  if HasBeast(Folder) then
  begin
    DelTree(Beast + '\images', True, True, True);
    DelTree(Beast + '\beast.v*.backup.json', False, True, False);
    DelTree(Beast + '\.beast.json.*', False, True, False);
    DeleteFile(Beast + '\beast.json');
    RemoveDir(Beast);
  end;
  DeleteFile(AddBackslash(Folder) + 'chat-beast.log');
  DeleteFile(AddBackslash(Folder) + 'chat-beast.log.1');
  DelTree(AddBackslash(Folder) + 'Backups\*.beastpack', False, True, False);
  DelTree(AddBackslash(Folder) + 'Backups\.*.tmp', False, True, False);
  RemoveDir(AddBackslash(Folder) + 'Backups');
  DeleteFile(AddBackslash(Folder) + 'settings.json');
  DelTree(AddBackslash(Folder) + '.settings.json.*', False, True, False);
  RemoveDir(Folder);
  RegDeleteKeyIncludingSubkeys(HKCU, '{#Key}');
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if (CurUninstallStep = usUninstall) and not UninstallSilent and HasBeast(SavedFolder) then
    DeleteBeast := AskToDeleteBeast(SavedFolder);
  if (CurUninstallStep = usPostUninstall) and DeleteBeast then
    DeleteSavedFiles(SavedFolder);
end;
