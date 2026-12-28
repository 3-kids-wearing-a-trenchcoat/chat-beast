; The Windows installer (ADRs 0044, 0045 and 0053), for Inno Setup 6. tools/build_windows.py runs it.

#define Name "Chat Beast"
#define Exe "ChatBeast.exe"
#define Address "https://github.com/3-kids-wearing-a-trenchcoat/chat-beast"
; The program reads the chosen folder from here (windows.py).
#define Key "Software\Chat Beast"
; This id makes a newer version replace an older one, so it must never change.
#define Id "{7A0C2C0B-5B0F-4E55-9C0E-5D8A6C1E3B42}"
; Windows lists the installed version here.
#define InstalledKey "Software\Microsoft\Windows\CurrentVersion\Uninstall\" + Id + "_is1"

[Setup]
AppId={{#Id}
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
const
  Replace = 0;
  ReplaceAndMove = 1;
  Uninstall = 2;

var
  // Only if Chat Beast is already installed.
  ChoicePage: TInputOptionWizardPage;
  InstalledVersion: String;
  FolderPage: TInputDirWizardPage;
  // The folder that was chosen before, or nothing.
  OldFolder: String;
  Uninstalling: Boolean;
  DeleteBeast: Boolean;

function ChosenFolder(Param: String): String;
begin
  Result := RemoveBackslashUnlessRoot(Trim(FolderPage.Values[0]));
end;

function HasBeast(Folder: String): Boolean;
begin
  Result := FileExists(AddBackslash(Folder) + 'beast\beast.json');
end;

// The version that's already there, or nothing. The program's files can be gone, if someone deleted them.
function FindInstalledVersion: String;
var
  Folder: String;
begin
  if not RegQueryStringValue(HKCU, '{#InstalledKey}', 'InstallLocation', Folder)
      or not FileExists(AddBackslash(Folder) + '{#Exe}')
      or not RegQueryStringValue(HKCU, '{#InstalledKey}', 'DisplayVersion', Result) then
    Result := '';
end;

// Below 0 if this installer has a newer version than the installed one, and above 0 if it has an older one.
function CompareInstalled: Integer;
var
  Installed, This: Int64;
begin
  if StrToVersion(InstalledVersion, Installed) and StrToVersion('{#Version}', This) then
    Result := ComparePackedVersion(Installed, This)
  else
    Result := -1;
end;

procedure CreateChoicePage;
var
  About, Verb: String;
begin
  if CompareInstalled < 0 then
  begin
    About := 'This updates it to version {#Version}. Your beast and your settings stay as they are.';
    Verb := 'Update';
  end
  else if CompareInstalled = 0 then
  begin
    About := 'This installer has the same version. Installing it again repairs Chat Beast if something doesn''t work. ' +
      'Your beast and your settings stay as they are.';
    Verb := 'Reinstall';
  end
  else
  begin
    About := 'Careful: this installer has the older version {#Version}. It may not be able to open a beast that was saved ' +
      'by version ' + InstalledVersion + '. If so, Chat Beast won''t start until you install the newer version again. ' +
      'Your beast isn''t changed or deleted.';
    Verb := 'Go back';
  end;
  ChoicePage := CreateInputOptionPage(wpWelcome, '{#Name} is already installed',
    'Version ' + InstalledVersion + ' is on this computer.', About, True, False);
  if Verb = 'Reinstall' then
    ChoicePage.Add('&Reinstall version {#Version}')
  else
    ChoicePage.Add('&' + Verb + ' to version {#Version}');
  ChoicePage.Add(Verb + ', and &change where my beast is saved');
  ChoicePage.Add('&Uninstall {#Name}');
  ChoicePage.SelectedValueIndex := Replace;
end;

procedure InitializeWizard;
var
  Moved, About: String;
begin
  InstalledVersion := FindInstalledVersion;
  if InstalledVersion <> '' then
    CreateChoicePage;

  if not RegQueryStringValue(HKCU, '{#Key}', 'Folder', OldFolder) then
    OldFolder := '';
  // Windows moves the documents when OneDrive's backup is turned on (installed.py).
  Moved := AddBackslash(ExpandConstant('{userdocs}')) + ExtractFileName(OldFolder);
  if (OldFolder <> '') and not DirExists(OldFolder) and HasBeast(Moved) then
    OldFolder := Moved;

  if (OldFolder <> '') and not DirExists(OldFolder) then
    About := 'The folder with your beast isn''t there anymore. If you moved it, click Browse and choose its new place. ' +
      'Otherwise, Chat Beast starts with a sample beast.'
  else
    About := 'It stays there when you update Chat Beast. If the folder already has a beast, that one is used.' + #13#10#13#10 +
      'To choose another folder, click Browse. Otherwise, click Next.';
  FolderPage := CreateInputDirPage(wpSelectDir, 'Where should your beast be saved?',
    'Its moods, images and settings go into this folder.', About, False, '{#Name}');
  FolderPage.Add('');
  // /SavedIn="..." chooses the folder when installing without the wizard.
  if OldFolder <> '' then
    FolderPage.Values[0] := ExpandConstant('{param:SavedIn|' + OldFolder + '}')
  else
    FolderPage.Values[0] := ExpandConstant('{param:SavedIn|{userdocs}\{#Name}}');
end;

// Whether it only replaces the program, without any more questions.
function OnlyReplaces: Boolean;
begin
  Result := (InstalledVersion <> '') and (ChoicePage.SelectedValueIndex = Replace) and DirExists(ChosenFolder(''));
end;

function ShouldSkipPage(PageID: Integer): Boolean;
begin
  Result := False;
  if PageID = FolderPage.ID then
    Result := OnlyReplaces
  else if PageID = wpReady then
    Result := OnlyReplaces
  else if PageID = wpSelectTasks then
    Result := InstalledVersion <> '';  // The choice from before is used.
end;

procedure NameNextButton(Sender: TObject);
begin
  if ChoicePage.SelectedValueIndex = Uninstall then
    WizardForm.NextButton.Caption := '&Uninstall'
  else if OnlyReplaces then
    WizardForm.NextButton.Caption := SetupMessage(msgButtonInstall)
  else
    WizardForm.NextButton.Caption := SetupMessage(msgButtonNext);
end;

procedure CurPageChanged(CurPageID: Integer);
begin
  if (InstalledVersion <> '') and (CurPageID = ChoicePage.ID) then
  begin
    ChoicePage.CheckListBox.OnClickCheck := @NameNextButton;
    NameNextButton(nil);
  end;
end;

// Starts the uninstaller, which asks before it does anything, and closes this installer.
procedure StartUninstaller;
var
  Command: String;
  Error: Integer;
begin
  if RegQueryStringValue(HKCU, '{#InstalledKey}', 'UninstallString', Command)
      and Exec(RemoveQuotes(Command), '', '', SW_SHOWNORMAL, ewNoWait, Error) then
  begin
    Uninstalling := True;
    WizardForm.Close;
  end
  else
    MsgBox('The uninstaller doesn''t start. Choose Reinstall or Update first, and then try again.', mbError, MB_OK);
end;

procedure CancelButtonClick(CurPageID: Integer; var Cancel, Confirm: Boolean);
begin
  if Uninstalling then
    Confirm := False;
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

// Choosing another folder doesn't move the beast, so it would look as if it was lost.
function LeavesBeastBehind(Folder: String): Boolean;
begin
  Result := HasBeast(OldFolder) and not HasBeast(Folder);
end;

function NextButtonClick(CurPageID: Integer): Boolean;
var
  Problem: String;
begin
  Result := True;
  if (InstalledVersion <> '') and (CurPageID = ChoicePage.ID) and (ChoicePage.SelectedValueIndex = Uninstall) then
  begin
    StartUninstaller;
    Result := False;
  end
  else if CurPageID = FolderPage.ID then
  begin
    Problem := FolderProblem(ChosenFolder(''));
    if Problem <> '' then
    begin
      SuppressibleMsgBox(Problem, mbError, MB_OK, IDOK);
      Result := False;
    end
    else if not WizardSilent and LeavesBeastBehind(ChosenFolder('')) then
      Result := MsgBox('There''s no beast in this folder, so Chat Beast would start with a sample beast there.' + #13#10#13#10 +
        'Your own beast stays in:' + #13#10 + OldFolder + #13#10#13#10 +
        'To take it with you, click No, copy everything in that folder to the new one, and then click Next again.' + #13#10#13#10 +
        'Do you want to start with a sample beast?', mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES;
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
