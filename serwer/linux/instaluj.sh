#!/bin/sh
# Instaluje albo aktualizuje serwer Miśki LL jako usługę systemd. Uruchom: sudo sh instaluj.sh
# Aktualizacja nie rusza ustawień, blokad, statystyk ani własnych map (/var/lib/miski-ll).
set -eu

KOD=/opt/miski-ll
USLUGA=/etc/systemd/system/miski-ll.service

blad() { echo "BŁĄD: $*" >&2; exit 1; }

[ "$(id -u)" -eq 0 ] || blad "uruchom z sudo: sudo sh instaluj.sh"
command -v systemctl >/dev/null || blad "ten system nie ma systemd"
cd "$(dirname "$0")"
[ -f server.py ] && [ -d mapy ] || blad "uruchom ten plik z rozpakowanego folderu miski-ll-serwer"
PYTHON=$(command -v python3) || blad "brak Pythona. Zainstaluj: sudo apt install python3"
"$PYTHON" -c 'import sys; sys.exit(sys.version_info < (3, 11))' || blad "potrzebny jest Python 3.11 lub nowszy (jest $("$PYTHON" -V))"

# konto bez hasła i bez logowania, tylko dla serwera gry
id miski-ll >/dev/null 2>&1 || useradd --system --user-group --home-dir /var/lib/miski-ll --shell /usr/sbin/nologin miski-ll

# nowy kod obok starego, potem szybka zamiana
rm -rf /opt/miski-ll.nowy /opt/miski-ll.stary
mkdir -p /opt/miski-ll.nowy
cp -r ./*.py mapy LICENSE Licencja.txt wersja.txt /opt/miski-ll.nowy/
chown -R root:root /opt/miski-ll.nowy
chmod -R u=rwX,go=rX /opt/miski-ll.nowy
if [ -f "$USLUGA" ]; then systemctl stop miski-ll; fi
if [ -d "$KOD" ]; then mv "$KOD" /opt/miski-ll.stary; fi
mv /opt/miski-ll.nowy "$KOD"
rm -rf /opt/miski-ll.stary

sed "s|@PYTHON@|$PYTHON|" miski-ll.service > "$USLUGA"
chmod 644 "$USLUGA"
systemctl daemon-reload

# na początku serwer przyjmuje tylko gry z tego komputera; otwarcie na internet to decyzja właściciela (patrz CZYTAJ.txt)
# tu też pada pytanie, czy pokazywać serwer na wspólnej liście w grze (tylko gdy w serwer.cfg nie ma jeszcze lista_internet)
install -d -o miski-ll -g miski-ll -m 0750 /var/lib/miski-ll
(cd "$KOD" && runuser -u miski-ll -- env HOME=/var/lib/miski-ll XDG_CONFIG_HOME=/var/lib PYTHONUTF8=1 "$PYTHON" -B -c \
    'import os; os.umask(0o077); from serwer_cfg import package_setup; package_setup("/var/lib/miski-ll/serwer.cfg")')
systemctl enable miski-ll
systemctl restart miski-ll
sleep 3
systemctl is-active --quiet miski-ll || blad "serwer nie wystartował. Szczegóły: sudo journalctl -u miski-ll -n 50"

echo
echo "Serwer Miśki LL działa i będzie startował razem z komputerem."
if grep -qi '^[[:space:]]*adres[[:space:]"=]*127\.' /var/lib/miski-ll/serwer.cfg; then
    echo "Przyjmuje połączenia tylko z tego komputera. Jak otworzyć go na internet: CZYTAJ.txt."
fi
if grep -qi '^[[:space:]]*lista_internet[[:space:]"=]*tak' /var/lib/miski-ll/serwer.cfg; then
    echo "Lista serwerów w internecie: TAK (otwarty serwer widzą wszyscy gracze). Wyłączenie: lista_internet \"nie\" w serwer.cfg."
else
    echo "Lista serwerów w internecie: NIE (serwera na niej nie ma)."
fi
echo "Ustawienia: /var/lib/miski-ll/serwer.cfg   (po zmianie: sudo systemctl restart miski-ll)"
