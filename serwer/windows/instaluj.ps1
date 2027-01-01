# Instaluje albo aktualizuje serwer Miski LL jako zadanie Harmonogramu (start razem z komputerem, bez logowania).
# Uruchamiaj przez instaluj.bat jako administrator. Ustawienia, blokady i statystyki zostaja przy aktualizacji.
# Tylko znaki ASCII: Windows PowerShell 5.1 zle czyta polskie litery w plikach bez BOM.
$ErrorActionPreference = 'Stop'
$TaskName = 'MiskiLL-Serwer'
$Code = Join-Path $env:ProgramFiles 'MiskiLL-Serwer'
$Data = Join-Path $env:ProgramData 'MiskiLL-Serwer'

function Fail($text) { Write-Host "BLAD: $text" -ForegroundColor Red; exit 1 }

$me = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $me.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Fail 'uruchom instaluj.bat jako administrator (prawy przycisk myszy).'
}

# Python 3.11+ zainstalowany dla wszystkich: konto serwera nie widzi programow z profilu uzytkownika
$Python = $null
foreach ($try in @(@('py', '-3'), @('python'))) {
    if (-not (Get-Command $try[0] -ErrorAction SilentlyContinue)) { continue }
    $options = @($try | Select-Object -Skip 1) + @('-c', 'import sys; print(sys.executable if sys.version_info >= (3, 11) else str())')
    $found = & $try[0] $options
    if ($LASTEXITCODE -eq 0 -and $found) { $Python = "$found".Trim(); break }
}
if (-not $Python) { Fail 'brak Pythona 3.11 lub nowszego. Zainstaluj go z https://www.python.org/downloads/windows/' }
if ($Python -like (Join-Path (Split-Path $env:PUBLIC) '*')) {
    Fail "Python jest zainstalowany tylko dla jednego uzytkownika ($Python). Zainstaluj go z opcja 'Install for all users'."
}

$old = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
if ($old) {
    Stop-ScheduledTask -TaskName $TaskName
    Start-Sleep -Seconds 2
}

New-Item -ItemType Directory -Force -Path $Code, (Join-Path $Code 'mapy'), (Join-Path $Data 'MiskiLL') | Out-Null
Remove-Item (Join-Path $Code '*.py')
Copy-Item (Join-Path $PSScriptRoot '*.py'), (Join-Path $PSScriptRoot '*.txt'), (Join-Path $PSScriptRoot 'LICENSE') $Code -Force
Copy-Item (Join-Path $PSScriptRoot 'mapy\*.json') (Join-Path $Code 'mapy') -Force

# konto LOCAL SERVICE (S-1-5-19) ma malo uprawnien; pisac moze tylko w folderze danych serwera
& icacls $Data /grant '*S-1-5-19:(OI)(CI)M' | Out-Null
if ($LASTEXITCODE -ne 0) { Fail "nie udalo sie nadac praw do $Data" }

# pytanie, czy pokazywac serwer na wspolnej liscie w grze (tylko gdy w serwer.cfg nie ma jeszcze lista_internet)
$Cfg = Join-Path $Data 'MiskiLL\serwer.cfg'
Push-Location $Code
& $Python -B -c 'import sys; from serwer_cfg import package_setup; package_setup(sys.argv[1])' $Cfg
$ok = $LASTEXITCODE -eq 0
Pop-Location
if (-not $ok) { Fail "nie udalo sie przygotowac pliku $Cfg" }

$action = New-ScheduledTaskAction -Execute $Python -Argument '-B uruchom.py' -WorkingDirectory $Code
$trigger = New-ScheduledTaskTrigger -AtStartup
$account = New-ScheduledTaskPrincipal -UserId 'S-1-5-19' -LogonType ServiceAccount -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 999 `
    -RestartInterval (New-TimeSpan -Minutes 1) -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Principal $account -Settings $settings `
    -Description 'Serwer gry Miski LL' -Force | Out-Null
Start-ScheduledTask -TaskName $TaskName
Start-Sleep -Seconds 4
if ((Get-ScheduledTask -TaskName $TaskName).State -ne 'Running') {
    Fail "serwer nie wystartowal. Szczegoly: $Data\MiskiLL\serwer.log"
}

Write-Host ''
Write-Host 'Serwer Miski LL dziala i bedzie startowal razem z komputerem.' -ForegroundColor Green
Write-Host 'Na poczatku przyjmuje polaczenia tylko z tego komputera. Jak otworzyc go na internet: CZYTAJ.txt.'
if (Select-String -Path $Cfg -Pattern '^\s*lista_internet[\s"=]*tak' -Quiet) {
    Write-Host 'Lista serwerow w internecie: TAK (otwarty serwer widza wszyscy gracze). Wylaczenie: lista_internet "nie" w serwer.cfg.'
} else {
    Write-Host 'Lista serwerow w internecie: NIE (serwera na niej nie ma).'
}
Write-Host "Ustawienia: $Data\MiskiLL\serwer.cfg"
