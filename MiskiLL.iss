; =====================================================================
;  MiskiLL.iss – instalator gry „Miśki LL” (Inno Setup 7; działa też z 6.3+)
;  Autor: Krzysztof Markowski
;
;  Budowanie: Buduj_Instalator.bat (buduje .exe w trybie katalogu, potem ten plik).
;  Ręcznie:   ISCC.exe /DAppVersion=0.0.4.0 MiskiLL.iss
;
;  AKTUALIZACJE: AppId poniżej NIGDY się nie zmienia. Dzięki temu nowszy
;  instalator rozpozna zainstalowaną grę, zainstaluje się w tym samym
;  folderze i podmieni pliki. Ustawienia gracza (%APPDATA%\MiskiLL) i jego
;  mapy (Dokumenty\MiskiLL\mapy) leżą poza folderem gry, więc zostają.
;
;  FOLDER „MOJE MAPY” (od 0.0.4.0): instalator go NIE zakłada. Przy instalacji
;  „dla wszystkich” {userdocs} to Dokumenty osoby, która wpisała hasło
;  administratora, a nie dziecka, które gra. Folder zakłada sama gra i serwer
;  przy starcie (na koncie, na którym są uruchomione), a skróty „Moje mapy”
;  i „Edytor map” idą przez MiskiLL-Serwer.exe z parametrem (--otworz-mapy,
;  --edytor), który najpierw zakłada folder. Instalator nie używa żadnych
;  folderów konkretnego użytkownika, więc ostrzeżenie UsedUserAreasWarning
;  znów jest włączone – gdyby ktoś je kiedyś dodał, Inno Setup przypomni.
;
;  ZAPORA (od 0.3.0.3): dwa pola wyboru na stronie zadań (tylko instalacja dla wszystkich):
;    „firewall”       – Zezwalaj na grę w sieciach prywatnych (domyślnie zaznaczone),
;    „firewallpublic” – Zezwalaj na grę w sieciach publicznych (domyślnie odznaczone).
;  Nazwa „firewall” zostaje (mkAktualizator podaje /TASKS="desktopicon,firewall").
;  Reguła „Miski LL” jest zawsze usuwana i dodawana od nowa wg zaznaczonych pól
;  (profile=private / public / private,public; oba odznaczone = brak reguły).
;  AKTUALIZACJA: instalator sprawdza (PowerShell Get-NetFirewallRule), czy obecna reguła
;  obejmuje sieci publiczne (ktoś odpowiedział „Tak” w oknie z wersji 0.0.4.12–0.3.0.2).
;  Jeśli tak: przy zwykłej instalacji pole „publiczne” jest już zaznaczone, a przy cichej
;  (np. mkAktualizator) zgoda na sieci publiczne zostaje, choć /TASKS jej nie wymienia.
;  Okna z pytaniem już nie ma – instalacja cicha niczego nie pyta.
;
;  SAMOAKTUALIZACJA (od 0.4.0.0): gra pobiera ten instalator z GitHuba i uruchamia go z
;  /SP- /SILENT /NORESTART /uruchomgre=1 (aktualizacja.py). Zadania i folder są wtedy takie jak
;  poprzednio, a /uruchomgre=1 włącza grę po instalacji (funkcja StartGame) na koncie gracza,
;  a nie administratora. Zwykła cicha instalacja (np. mkAktualizator) gry nie włącza.
;  Nazwy pliku MiskiLL-Instalator-<wersja>.exe nie zmieniać: gra szuka właśnie takiej.
; =====================================================================

#ifndef AppVersion
  #define AppVersion "0.0.4.0"
#endif
#define AppName      "Miśki LL"
#define AppPublisher "Krzysztof Markowski"
#define AppExe       "MiskiLL.exe"
#define ServerExe    "MiskiLL-Serwer.exe"
#define SourceDir    "dist\MiskiLL"
#define FirewallRule "Miski LL"
#define AppURL       "https://github.com/StaryDooh/MiskiLL"
#define IssuesURL    "https://github.com/StaryDooh/MiskiLL/issues"
#define UpdatesURL   "https://github.com/StaryDooh/MiskiLL/releases/latest"

[Setup]
AppId={{0D980341-C552-427A-A788-786869002B9D}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL={#AppURL}
AppSupportURL={#AppURL}
AppUpdatesURL={#UpdatesURL}
AppCopyright=© {#AppPublisher}
VersionInfoVersion={#AppVersion}
VersionInfoCompany={#AppPublisher}
VersionInfoDescription=Instalator gry {#AppName}
VersionInfoProductName={#AppName}
VersionInfoProductVersion={#AppVersion}
; licencja (MIT + wyłączenie odpowiedzialności + cudze biblioteki) do akceptacji w instalatorze
LicenseFile=Licencja.txt
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
UsePreviousAppDir=yes
; Instalacja dla wszystkich (z uprawnieniami administratora, z regułą zapory)
; albo – po wyborze w okienku – tylko dla siebie, bez administratora.
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=.
OutputBaseFilename=MiskiLL-Instalator-{#AppVersion}
SetupIconFile=miski.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
WizardStyle=modern
Compression=lzma2/max
SolidCompression=yes
; zamknij grę i serwer, jeśli są uruchomione podczas aktualizacji
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "polish"; MessagesFile: "compiler:Languages\Polish.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "firewall"; Description: "Zezwalaj na grę w sieciach prywatnych (domowych)"; GroupDescription: "Zapora Windows:"; Check: IsAdminInstallMode
Name: "firewallpublic"; Description: "Zezwalaj na grę w sieciach publicznych (gdy Windows uzna Wi-Fi za publiczne)"; GroupDescription: "Zapora Windows:"; Flags: unchecked; Check: IsAdminInstallMode

[InstallDelete]
; przy aktualizacji usuń stare biblioteki, żeby nie mieszały się z nowymi
Type: filesandordirs; Name: "{app}\_internal"
; skróty o starych nazwach (do 0.0.0.6)
Type: files; Name: "{group}\{#AppName} – serwer.lnk"
Type: files; Name: "{group}\{#AppName} – edytor map.lnk"
; 0.0.6.12: wszystkie stare mapy w folderze gry są usuwane przed instalacją (mapy przerobione pod nowe bronie);
; instalator kopiuje potem tylko nowe. Mapy w Dokumenty\MiskiLL\mapy zostają nietknięte.
Type: filesandordirs; Name: "{app}\mapy"
; 0.3.0.20: instrukcja jest w Instrukcja_MiskiLL.pdf; stary plik tekstowy znika przy aktualizacji
Type: files; Name: "{app}\Instrukcja.txt"

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; Comment: "Zagraj w {#AppName}"
Name: "{group}\Serwer gry"; Filename: "{app}\{#ServerExe}"; WorkingDir: "{app}"; Comment: "Załóż grę w sieci domowej (z botami)"
; „Edytor map” i „Moje mapy” przez serwer: najpierw zakłada Dokumenty\MiskiLL\mapy osoby, która kliknęła
Name: "{group}\Edytor map"; Filename: "{app}\{#ServerExe}"; Parameters: "--edytor"; WorkingDir: "{app}"; IconFilename: "{app}\miski.ico"; Comment: "Twórz własne mapy w przeglądarce"
Name: "{group}\Instrukcja"; Filename: "{app}\Instrukcja_MiskiLL.pdf"; Comment: "Jak włączyć serwer, dodać boty i zagrać (PDF)"
; skrót internetowy (.url) do najnowszego wydania gry na GitHubie
Name: "{group}\Aktualizacja"; Filename: "{#UpdatesURL}"
; skrót internetowy do zgłoszeń na GitHubie (od 0.2.1.4)
Name: "{group}\Zgłoś problem z grą"; Filename: "{#IssuesURL}"
Name: "{group}\Moje mapy"; Filename: "{app}\{#ServerExe}"; Parameters: "--otworz-mapy"; WorkingDir: "{app}"; IconFilename: "{sys}\shell32.dll"; IconIndex: 3; Comment: "Folder Dokumenty\MiskiLL\mapy – tu zapisuj mapy z edytora"
Name: "{group}\Odinstaluj {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
; reguły zapory: najpierw usuwamy stare (żeby się nie dublowały i żeby odznaczone pole naprawdę
; zabierało zgodę), potem dodajemy wg zaznaczonych pól – patrz FirewallProfiles w [Code]
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall delete rule name=""{#FirewallRule}"""; Flags: runhidden; Check: IsAdminInstallMode
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall add rule name=""{#FirewallRule}"" dir=in action=allow program=""{app}\{#ServerExe}"" enable=yes profile={code:FirewallProfiles}"; Flags: runhidden; Check: FirewallWanted
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall add rule name=""{#FirewallRule}"" dir=in action=allow program=""{app}\{#AppExe}"" enable=yes profile={code:FirewallProfiles}"; Flags: runhidden; Check: FirewallWanted
Filename: "{app}\Instrukcja_MiskiLL.pdf"; Description: "Pokaż instrukcję"; Flags: postinstall shellexec skipifsilent nowait unchecked
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppName}}"; WorkingDir: "{app}"; Flags: nowait postinstall skipifsilent
; samoaktualizacja: gra wraca sama
Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; Flags: nowait skipifnotsilent runasoriginaluser; Check: StartGame

[UninstallRun]
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall delete rule name=""{#FirewallRule}"""; Flags: runhidden; RunOnceId: "UsunRegulyZapory"; Check: IsAdminInstallMode

[Code]
var
  HadPublic: Boolean;        // obecna reguła „Miski LL” obejmuje już sieci publiczne
  PublicPreset: Boolean;     // pole „publiczne” zaznaczone za nas tylko raz (można je potem odznaczyć)

// Czy istniejąca reguła zapory obejmuje sieci publiczne? (PowerShell, bez okna; nazwy profili
// są po angielsku niezależnie od języka Windows: „Private, Public”, „Any”…). Błąd = nie.
function RuleAllowsPublic: Boolean;
var
  Tmp, Params: String;
  ResultCode: Integer;
  RuleText: AnsiString;
begin
  Result := False;
  Tmp := ExpandConstant('{tmp}\zapora.txt');
  Params := '-NoProfile -NonInteractive -ExecutionPolicy Bypass -Command "' +
    '$p = @(Get-NetFirewallRule -DisplayName ''{#FirewallRule}'' -ErrorAction SilentlyContinue | ' +
    'ForEach-Object { $_.Profile.ToString() }) -join '';''; ' +
    'Set-Content -LiteralPath ''' + Tmp + ''' -Value $p -Encoding Ascii"';
  if Exec(ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'), Params, '', SW_HIDE,
          ewWaitUntilTerminated, ResultCode) and (ResultCode = 0) and LoadStringFromFile(Tmp, RuleText) then
    Result := (Pos('Public', RuleText) > 0) or (Pos('Any', RuleText) > 0);
end;

procedure InitializeWizard;
begin
  HadPublic := False;
  PublicPreset := False;
  if IsAdminInstallMode then
    HadPublic := RuleAllowsPublic;
end;

// Zwykła instalacja: ktoś wcześniej zgodził się na sieci publiczne – pole jest już zaznaczone.
procedure CurPageChanged(CurPageID: Integer);
begin
  if (CurPageID = wpSelectTasks) and HadPublic and not PublicPreset then
  begin
    PublicPreset := True;
    WizardSelectTasks('firewallpublic');
  end;
end;

function AllowPublic: Boolean;
begin
  // instalacja cicha: /TASKS mkAktualizatora nie zna pola „publiczne”, więc wcześniejszej zgody nie zabieramy
  Result := WizardIsTaskSelected('firewallpublic') or (WizardSilent and HadPublic);
end;

// Profile dla reguł zapory w [Run] wg zaznaczonych pól; '' = nie dodawać reguły.
function FirewallProfiles(Param: String): String;
begin
  Result := '';
  if WizardIsTaskSelected('firewall') then
    Result := 'private';
  if AllowPublic then
  begin
    if Result <> '' then
      Result := Result + ',';
    Result := Result + 'public';
  end;
end;

// Czy instalator uruchomiła gra, żeby się zaktualizować?
function StartGame: Boolean;
begin
  Result := ExpandConstant('{param:uruchomgre|0}') = '1';
end;

function FirewallWanted: Boolean;
begin
  Result := IsAdminInstallMode and (FirewallProfiles('') <> '');
end;
