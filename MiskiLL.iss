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
;  ZAPORA (od 0.0.4.12): zadanie „firewall” dodaje regułę dla sieci prywatnej. Gdy jest
;  zaznaczone, po kliknięciu „Dalej” na stronie zadań pokazuje się okno z pytaniem, czy
;  zezwolić na grę także w sieciach PUBLICZNYCH (Windows często tak oznacza nowe Wi-Fi
;  i wtedy gra nie widzi serwera). „Tak” = reguła profile=private,public, „Nie” (domyślnie,
;  także przy instalacji cichej) = tylko private. Patrz [Code] i {code:FirewallProfiles}.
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
Name: "firewall"; Description: "Zezwól na grę w sieci domowej (reguła Zapory Windows dla sieci prywatnej)"; GroupDescription: "Sieć:"; Check: IsAdminInstallMode

[InstallDelete]
; przy aktualizacji usuń stare biblioteki, żeby nie mieszały się z nowymi
Type: filesandordirs; Name: "{app}\_internal"
; skróty o starych nazwach (do 0.0.0.6)
Type: files; Name: "{group}\{#AppName} – serwer.lnk"
Type: files; Name: "{group}\{#AppName} – edytor map.lnk"
; 0.0.6.12: wszystkie stare mapy w folderze gry są usuwane przed instalacją (mapy przerobione pod nowe bronie);
; instalator kopiuje potem tylko nowe. Mapy w Dokumenty\MiskiLL\mapy zostają nietknięte.
Type: filesandordirs; Name: "{app}\mapy"

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; Comment: "Zagraj w {#AppName}"
Name: "{group}\Serwer gry"; Filename: "{app}\{#ServerExe}"; WorkingDir: "{app}"; Comment: "Załóż grę w sieci domowej (z botami)"
; „Edytor map” i „Moje mapy” przez serwer: najpierw zakłada Dokumenty\MiskiLL\mapy osoby, która kliknęła
Name: "{group}\Edytor map"; Filename: "{app}\{#ServerExe}"; Parameters: "--edytor"; WorkingDir: "{app}"; IconFilename: "{app}\miski.ico"; Comment: "Twórz własne mapy w przeglądarce"
Name: "{group}\Instrukcja"; Filename: "{app}\Instrukcja.txt"; Comment: "Jak włączyć serwer, dodać boty i zagrać"
; skrót internetowy (.url) do najnowszego wydania gry na GitHubie
Name: "{group}\Aktualizacja"; Filename: "{#UpdatesURL}"
; skrót internetowy do zgłoszeń na GitHubie (od 0.2.1.4)
Name: "{group}\Zgłoś problem z grą"; Filename: "{#IssuesURL}"
Name: "{group}\Moje mapy"; Filename: "{app}\{#ServerExe}"; Parameters: "--otworz-mapy"; WorkingDir: "{app}"; IconFilename: "{sys}\shell32.dll"; IconIndex: 3; Comment: "Folder Dokumenty\MiskiLL\mapy – tu zapisuj mapy z edytora"
Name: "{group}\Odinstaluj {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
; reguły zapory (najpierw usuwamy stare, żeby się nie dublowały przy aktualizacji)
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall delete rule name=""{#FirewallRule}"""; Flags: runhidden; Tasks: firewall
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall add rule name=""{#FirewallRule}"" dir=in action=allow program=""{app}\{#ServerExe}"" enable=yes profile={code:FirewallProfiles}"; Flags: runhidden; Tasks: firewall
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall add rule name=""{#FirewallRule}"" dir=in action=allow program=""{app}\{#AppExe}"" enable=yes profile={code:FirewallProfiles}"; Flags: runhidden; Tasks: firewall
Filename: "{app}\Instrukcja.txt"; Description: "Pokaż instrukcję"; Flags: postinstall shellexec skipifsilent nowait unchecked
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppName}}"; WorkingDir: "{app}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall delete rule name=""{#FirewallRule}"""; Flags: runhidden; RunOnceId: "UsunRegulyZapory"; Check: IsAdminInstallMode

[Code]
var
  AllowPublic: Boolean;   // odpowiedź z okna „Zezwolić także w sieciach publicznych?”

// Profile dla reguł zapory w [Run]: zawsze sieć prywatna, po „Tak” także publiczna.
function FirewallProfiles(Param: String): String;
begin
  if AllowPublic then
    Result := 'private,public'
  else
    Result := 'private';
end;

// Po stronie zadań: gdy zaznaczono regułę zapory, pytamy jeszcze o sieci publiczne.
// Przy instalacji cichej (np. mkAktualizator) pytania NIE ma - zostaje tylko sieć prywatna.
// (NextButtonClick jest wołane także przy /SILENT i /VERYSILENT, a zwykły MsgBox nie jest
// wyciszany przez /SUPPRESSMSGBOXES - bez tego warunku instalator czekałby na odpowiedź.)
function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if CurPageID = wpSelectTasks then
  begin
    AllowPublic := False;
    if WizardIsTaskSelected('firewall') and not WizardSilent then
      AllowPublic := MsgBox('Zezwolić na grę w sieci także wtedy, gdy Windows uzna sieć za PUBLICZNĄ?' + #13#10#13#10 +
        'Windows często oznacza nowe Wi-Fi jako sieć publiczną – wtedy gra nie znajdzie serwera ' +
        'na innym komputerze, chociaż wszystkie są w tym samym domu.' + #13#10#13#10 +
        'Tak – gra działa w sieci prywatnej i publicznej.' + #13#10 +
        'Nie – gra działa tylko w sieci prywatnej (bezpieczniej, gdy laptop bywa w kawiarni, hotelu czy szkole; ' +
        'sieć domową trzeba wtedy w Windows ustawić jako prywatną).',
        mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES;
  end;
end;
