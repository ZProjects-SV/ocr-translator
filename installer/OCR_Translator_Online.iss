#define MyAppName "OCR Translator"
#define MyAppVersion "2.0.4"
#define MyAppPublisher "ZProjects"
#define MyAppExeName "OCR_Translator.exe"
#define MyUpdaterExeName "OCR_Translator_Updater.exe"

#define MyArchiveName "OCR_Translator_Portable_" + MyAppVersion + ".zip"
#define MyArchiveURL "https://github.com/ZProjects-SV/ocr-translator/releases/download/v" + MyAppVersion + "/" + MyArchiveName
#define MyArchiveSHA256 "0d3a928fea627da8e205cf74dba67f2f32f6559d3cab71a67230c2c88f1f5b6f"
#define MyPayloadSize "1395864371"

[Setup]
AppId={{133FE0F9-7377-45FC-8346-E9BC7B1A8F5F}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}

DefaultDirName={localappdata}\Programs\{#MyAppName}
UsePreviousAppDir=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

UninstallDisplayIcon={app}\{#MyAppExeName}
DisableProgramGroupPage=yes
UsePreviousTasks=yes

CloseApplications=yes
RestartApplications=no
SetupMutex=ZProjects_OCR_Translator_Setup

WizardStyle=modern
SetupIconFile=C:\Users\jose7\OneDrive\Escritorio\Programacion\Python\OCR+TRANSLATER\source\resources\icon.ico
OutputDir=D:\Users\jose7\Documents\Programas
OutputBaseFilename=OCR_Translator_Setup

ArchiveExtraction=full
ExtraDiskSpaceRequired={#MyPayloadSize}

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "pt"; MessagesFile: "compiler:Languages\Portuguese.isl"
Name: "fr"; MessagesFile: "compiler:Languages\French.isl"
Name: "de"; MessagesFile: "compiler:Languages\German.isl"
Name: "it"; MessagesFile: "compiler:Languages\Italian.isl"
Name: "ja"; MessagesFile: "compiler:Languages\Japanese.isl"
Name: "ko"; MessagesFile: "compiler:Languages\Korean.isl"
Name: "zhcn"; MessagesFile: "compiler:Languages\ChineseSimplified.isl"
Name: "ru"; MessagesFile: "compiler:Languages\Russian.isl"

[CustomMessages]
en.DownloadTitle=Downloading required files...
en.DownloadError=Could not download or verify the required package.%n%n%1
en.ExtractTitle=Preparing application files
en.ExtractDesc=Please wait while the application files are extracted.
en.ExtractError=Could not prepare or replace the application files. Close OCR Translator before trying again.%n%n%1
en.InvalidPayload=The ZIP is missing %1 or the _internal folder.
en.BackupKept=The previous files could not be fully restored. The backup was kept here:%n%1

es.DownloadTitle=Descargando los archivos necesarios...
es.DownloadError=No se pudo descargar o verificar el paquete requerido.%n%n%1
es.ExtractTitle=Preparando los archivos de la aplicación
es.ExtractDesc=Espera mientras se extraen los archivos de la aplicación.
es.ExtractError=No se pudieron preparar o reemplazar los archivos de la aplicación. Cierra OCR Translator antes de volver a intentarlo.%n%n%1
es.InvalidPayload=El ZIP no contiene %1 o la carpeta _internal.
es.BackupKept=No se pudieron restaurar todos los archivos anteriores. El respaldo se conservó aquí:%n%1

pt.DownloadTitle=Baixando os arquivos necessários...
pt.DownloadError=Não foi possível baixar ou verificar o pacote necessário.%n%n%1
pt.ExtractTitle=Preparando os arquivos do aplicativo
pt.ExtractDesc=Aguarde enquanto os arquivos do aplicativo são extraídos.
pt.ExtractError=Não foi possível preparar ou substituir os arquivos. Feche o OCR Translator antes de tentar novamente.%n%n%1
pt.InvalidPayload=O ZIP não contém %1 ou a pasta _internal.
pt.BackupKept=Não foi possível restaurar todos os arquivos anteriores. O backup está em:%n%1

fr.DownloadTitle=Téléchargement des fichiers requis...
fr.DownloadError=Impossible de télécharger ou de vérifier le paquet requis.%n%n%1
fr.ExtractTitle=Préparation des fichiers de l’application
fr.ExtractDesc=Veuillez patienter pendant l’extraction des fichiers de l’application.
fr.ExtractError=Impossible de préparer ou de remplacer les fichiers. Fermez OCR Translator avant de réessayer.%n%n%1
fr.InvalidPayload=Le fichier ZIP ne contient pas %1 ou le dossier _internal.
fr.BackupKept=Impossible de restaurer tous les anciens fichiers. La sauvegarde se trouve ici :%n%1

de.DownloadTitle=Erforderliche Dateien werden heruntergeladen...
de.DownloadError=Das erforderliche Paket konnte nicht heruntergeladen oder überprüft werden.%n%n%1
de.ExtractTitle=Anwendungsdateien werden vorbereitet
de.ExtractDesc=Bitte warten Sie, während die Anwendungsdateien entpackt werden.
de.ExtractError=Die Dateien konnten nicht vorbereitet oder ersetzt werden. Schließen Sie OCR Translator, bevor Sie es erneut versuchen.%n%n%1
de.InvalidPayload=Im ZIP-Archiv fehlt %1 oder der Ordner _internal.
de.BackupKept=Die bisherigen Dateien konnten nicht vollständig wiederhergestellt werden. Die Sicherung befindet sich hier:%n%1

it.DownloadTitle=Download dei file necessari...
it.DownloadError=Impossibile scaricare o verificare il pacchetto richiesto.%n%n%1
it.ExtractTitle=Preparazione dei file dell’applicazione
it.ExtractDesc=Attendi mentre vengono estratti i file dell’applicazione.
it.ExtractError=Impossibile preparare o sostituire i file. Chiudi OCR Translator prima di riprovare.%n%n%1
it.InvalidPayload=Nel file ZIP manca %1 o la cartella _internal.
it.BackupKept=Impossibile ripristinare tutti i file precedenti. Il backup è stato conservato qui:%n%1

ja.DownloadTitle=必要なファイルをダウンロードしています...
ja.DownloadError=必要なパッケージをダウンロードまたは検証できませんでした。%n%n%1
ja.ExtractTitle=アプリケーションファイルを準備しています
ja.ExtractDesc=ファイルの展開が完了するまでお待ちください。
ja.ExtractError=ファイルを準備または置換できませんでした。OCR Translator を終了してから再試行してください。%n%n%1
ja.InvalidPayload=ZIP に %1 または _internal フォルダーがありません。
ja.BackupKept=以前のファイルを完全に復元できませんでした。バックアップの場所:%n%1

ko.DownloadTitle=필수 파일을 다운로드하는 중...
ko.DownloadError=필수 패키지를 다운로드하거나 확인하지 못했습니다.%n%n%1
ko.ExtractTitle=애플리케이션 파일을 준비하는 중
ko.ExtractDesc=파일 압축을 푸는 동안 잠시 기다려 주세요.
ko.ExtractError=파일을 준비하거나 교체하지 못했습니다. 다시 시도하기 전에 OCR Translator를 종료해 주세요.%n%n%1
ko.InvalidPayload=ZIP에 %1 또는 _internal 폴더가 없습니다.
ko.BackupKept=이전 파일을 모두 복원하지 못했습니다. 백업 위치:%n%1

zhcn.DownloadTitle=正在下载所需文件...
zhcn.DownloadError=无法下载或验证所需的软件包。%n%n%1
zhcn.ExtractTitle=正在准备应用程序文件
zhcn.ExtractDesc=正在解压应用程序文件，请稍候。
zhcn.ExtractError=无法准备或替换应用程序文件。请关闭 OCR Translator 后重试。%n%n%1
zhcn.InvalidPayload=ZIP 中缺少 %1 或 _internal 文件夹。
zhcn.BackupKept=无法完全恢复旧文件。备份保留在以下位置：%n%1

ru.DownloadTitle=Загрузка необходимых файлов...
ru.DownloadError=Не удалось загрузить или проверить необходимый пакет.%n%n%1
ru.ExtractTitle=Подготовка файлов приложения
ru.ExtractDesc=Подождите, пока будут распакованы файлы приложения.
ru.ExtractError=Не удалось подготовить или заменить файлы приложения. Закройте OCR Translator и повторите попытку.%n%n%1
ru.InvalidPayload=В ZIP-архиве отсутствует файл %1 или папка _internal.
ru.BackupKept=Не удалось полностью восстановить прежние файлы. Резервная копия сохранена здесь:%n%1

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; \
  GroupDescription: "{cm:AdditionalIcons}"

[Dirs]
Name: "{app}"

[Registry]
Root: HKCU; Subkey: "Software\ZProjects\OCR Translator"; \
  ValueType: string; ValueName: "Language"; ValueData: "{language}"; \
  Flags: uninsdeletevalue uninsdeletekeyifempty

[Icons]
Name: "{autoprograms}\{#MyAppName}"; \
  Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"

Name: "{autodesktop}\{#MyAppName}"; \
  Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; \
  Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; \
  Flags: nowait postinstall skipifsilent

[UninstallDelete]
; Solo se eliminan el EXE y los archivos privados de PyInstaller.
Type: files; Name: "{app}\{#MyAppExeName}"
Type: files; Name: "{app}\{#MyUpdaterExeName}"
Type: filesandordirs; Name: "{app}\_internal"
Type: dirifempty; Name: "{app}"

[Code]
var
  DownloadPage: TDownloadWizardPage;
  ExtractionPage: TExtractionWizardPage;

procedure InitializeWizard;
begin
  DownloadPage := CreateDownloadPage(
    SetupMessage(msgWizardPreparing),
    CustomMessage('DownloadTitle'),
    nil);
  DownloadPage.ShowBaseNameInsteadOfUrl := True;

  ExtractionPage := CreateExtractionPage(
    CustomMessage('ExtractTitle'),
    CustomMessage('ExtractDesc'),
    nil);
  ExtractionPage.ShowArchiveInsteadOfFile := True;
end;

function CreateWorkDir(const AppDir, Prefix: String): String;
var
  Candidate: String;
  Attempt: Integer;
begin
  Attempt := 1;
  repeat
    Candidate := AppDir + '\' + Prefix + IntToStr(Attempt);
    Attempt := Attempt + 1;
  until (not DirExists(Candidate)) and (not FileExists(Candidate));

  if not CreateDir(Candidate) then
    RaiseException(Candidate);

  Result := Candidate;
end;

procedure MoveOrFail(const SourcePath, DestPath: String);
begin
  if not RenameFile(SourcePath, DestPath) then
    RaiseException(SourcePath + ' -> ' + DestPath);
end;

function TryRestoreMove(
  const SourcePath, DestPath: String): Boolean;
begin
  Result := RenameFile(SourcePath, DestPath);
  if not Result then
    Log('Restore failed: ' + SourcePath + ' -> ' + DestPath);
end;

procedure ReplacePayload(const AppDir, StageDir: String);
var
  BackupDir, AppExe, AppInternal, AppUpdater, StageExe, StageInternal, StageUpdater: String;
  BackupExe, BackupInternal, BackupUpdater, ErrorText: String;
  OldExeMoved, OldInternalMoved, OldUpdaterMoved, NewInternalMoved, NewUpdaterMoved, Restored: Boolean;
begin
  AppExe := AppDir + '\{#MyAppExeName}';
  AppInternal := AppDir + '\_internal';
  AppUpdater := AppDir + '\{#MyUpdaterExeName}';
  StageExe := StageDir + '\{#MyAppExeName}';
  StageInternal := StageDir + '\_internal';
  StageUpdater := StageDir + '\{#MyUpdaterExeName}';

  BackupDir := CreateWorkDir(AppDir, '.ocr-setup-backup-');
  BackupExe := BackupDir + '\{#MyAppExeName}';
  BackupInternal := BackupDir + '\_internal';
  BackupUpdater := BackupDir + '\{#MyUpdaterExeName}';

  OldExeMoved := False;
  OldInternalMoved := False;
  OldUpdaterMoved := False;
  NewInternalMoved := False;
  NewUpdaterMoved := False;

  try
    if FileExists(AppExe) then
    begin
      MoveOrFail(AppExe, BackupExe);
      OldExeMoved := True;
    end;

    if DirExists(AppInternal) then
    begin
      MoveOrFail(AppInternal, BackupInternal);
      OldInternalMoved := True;
    end;

    if FileExists(StageUpdater) and FileExists(AppUpdater) then
    begin
      MoveOrFail(AppUpdater, BackupUpdater);
      OldUpdaterMoved := True;
    end;

    MoveOrFail(StageInternal, AppInternal);
    NewInternalMoved := True;

    if FileExists(StageUpdater) then
    begin
      MoveOrFail(StageUpdater, AppUpdater);
      NewUpdaterMoved := True;
    end;

    { El EXE nuevo se coloca al final }
    MoveOrFail(StageExe, AppExe);
  except
    ErrorText := GetExceptionMessage;
    Restored := True;

    if NewUpdaterMoved then
      if not TryRestoreMove(AppUpdater, StageUpdater) then
        Restored := False;

    if NewInternalMoved then
      if not TryRestoreMove(AppInternal, StageInternal) then
        Restored := False;

    if OldUpdaterMoved then
      if not TryRestoreMove(BackupUpdater, AppUpdater) then
        Restored := False;

    if OldInternalMoved then
      if not TryRestoreMove(BackupInternal, AppInternal) then
        Restored := False;

    if OldExeMoved then
      if not TryRestoreMove(BackupExe, AppExe) then
        Restored := False;

    if not Restored then
      RaiseException(ErrorText + #13#10#13#10 +
        FmtMessage(CustomMessage('BackupKept'), [BackupDir]));

    RemoveDir(BackupDir);
    RaiseException(ErrorText);
  end;

  { Solo se elimina este respaldo después de un intercambio correcto }
  if not DelTree(BackupDir, True, True, True) then
    Log('Could not fully remove the previous payload: ' + BackupDir);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  ArchivePath, AppDir, StageDir: String;
begin
  Result := '';
  StageDir := '';

  DownloadPage.Clear;
  DownloadPage.Add(
    '{#MyArchiveURL}',
    '{#MyArchiveName}',
    '{#MyArchiveSHA256}');

  DownloadPage.Show;
  try
    try
      DownloadPage.Download;
    except
      Result := FmtMessage(
        CustomMessage('DownloadError'), [GetExceptionMessage]);
      Exit;
    end;
  finally
    DownloadPage.Hide;
  end;

  ArchivePath := ExpandConstant('{tmp}\{#MyArchiveName}');
  AppDir := ExpandConstant('{app}');

  try
    try
      if not ForceDirectories(AppDir) then
        RaiseException(AppDir);

      StageDir := CreateWorkDir(AppDir, '.ocr-setup-stage-');

      ExtractionPage.Clear;
      ExtractionPage.Add(ArchivePath, StageDir, True);
      ExtractionPage.Show;
      try
        ExtractionPage.Extract;
      finally
        ExtractionPage.Hide;
      end;

      if (not FileExists(StageDir + '\{#MyAppExeName}')) or
         (not DirExists(StageDir + '\_internal')) then
        RaiseException(FmtMessage(
          CustomMessage('InvalidPayload'), ['{#MyAppExeName}']));

      ReplacePayload(AppDir, StageDir);
    except
      Result := FmtMessage(
        CustomMessage('ExtractError'), [GetExceptionMessage]);
    end;
  finally
    if StageDir <> '' then
      if not DelTree(StageDir, True, True, True) then
        Log('Could not fully remove the staging folder: ' + StageDir);
  end;
end;