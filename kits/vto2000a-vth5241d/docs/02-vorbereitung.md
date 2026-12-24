# 02 — Vorbereitung und Sicherung

## Linux-Werkzeuge

Du brauchst Python 3.11 oder neuer, GNU make, einen C-Compiler, zlib-Header,
7-Zip, iproute2, arping und tcpdump. Der Referenzbau lief auf Linux mit Python
3.13. Die Images benötigen keinen ARM-Crosscompiler für die reine
Profilpersonalisierung. Du führst den alten SquashFS-Builder auf dem Build-Rechner
aus, nicht auf dem VTH.

Für Debian/Ubuntu sind die Paketnamen typischerweise:

```bash
sudo apt-get install python3 make gcc zlib1g-dev 7zip iproute2 iputils-arping tcpdump
```

Bei älteren Distributionen heißt 7-Zip `p7zip-full`. Entscheidend sind der
Befehl `7z` und dessen Fähigkeit, SquashFS 3.1 und 7z/BCJ/LZMA zu lesen.
Die mitgelieferte Makefile baut den historischen Dateisystem-Builder mit
Kompatibilitätskorrekturen für aktuelle glibc/GCC. Verwende kein modernes
SquashFS-4-Image als Ersatz.

```bash
sha256sum -c SHA256SUMS
python3 tools/wizard.py --output private/profile.json
python3 tools/render.py private/profile.json --output build/config
python3 tools/firmware.py private/profile.json --output build/firmware
```

Für eine Änderung am SIP-Core-Quellcode brauchst du zusätzlich Node.js/npm:

```bash
cd source/sipcore
npm ci --include=dev --ignore-scripts
npm run build
```

Danach kopierst du `custom_components/sip_core/www/sip_core.js` und dessen
`.LICENSE.txt` zurück nach `../../templates/ha/custom_components/sip_core/www/`
und renderst dein Profil erneut. Für die unveränderte ausgelieferte Version
ist dieser Node-Bau nicht nötig; das fertige Bundle liegt bei.

Die Integritätsprüfung bezieht sich auf den unveränderten Download. Eigene
Build-Ausgaben liegen außerhalb des Release-Manifests.

## Einmalige Angaben

Der Assistent erfasst Domain, HA-Adresse, Gateway, Tailnet-Adresse, Linux-
Interface, Gerätetitel, Kontakttexte, Rufnummern, LAN-/WLAN-Adressen, HA-UUIDs,
SIP-IDs, Companion-Dienste, Kennwörter, SOS/Hausruf und optional WLAN/IP-Kamera.
Die unterstützten Namen enthalten Buchstaben, Ziffern, Leerzeichen sowie
`& . _ -`, maximal 48 UTF-8-Bytes. Anführungszeichen werden abgewiesen, damit
ein Name nicht unbeabsichtigt Python-, JavaScript- oder Rufplansyntax wird.

`ha_id` ist die interne HA-Benutzer-ID, kein Anzeigename, kein Loginname und
keine Person-Entity. Du findest sie als Administrator in der Benutzerverwaltung
bzw. in einer authentifizierten Benutzerinventur. Bearbeite `.storage/auth`
nicht von Hand. Jeder Benutzer benötigt eine eigene SIP-ID.

`notify` ist beispielsweise `mobile_app_alex_phone`, ohne `notify.` davor.
Trage den tatsächlich vorhandenen Companion-Dienst ein. Ein HA-Benutzerkonto
allein erzeugt keinen mobilen Benachrichtigungsdienst. Leer bedeutet: kein Push
für diesen Benutzer, Vordergrundtelefonie bleibt separat möglich.

## Zugangsdaten ohne Chat oder Shell-History

```bash
python3 tools/access.py private/r2-legacy-access.json
```

Der Befehl fragt das vorhandene Netzwerkkennwort verdeckt ab. Es steht weder in
den Befehlsargumenten noch im Terminalausdruck. Der Display-/Projekt-PIN ist
nicht automatisch dieses Kennwort. Bei der Referenzmigration war der Zugang
unter VTH 3.200 ein anderer als nach dem SIP-4.3-Wechsel. Ein lokaler Reset war
nach Wiederfinden des richtigen historischen Zugangs nicht nötig.

Wenn du bereits SOPS/age nutzt, kannst du die Datei mit deinem eigenen Empfänger
verschlüsseln. Ersetze den Beispiel-Empfänger vor Ausführung:

```bash
sops --encrypt --age age1DEIN_EIGENER_EMPFÄNGER private/r2-legacy-access.json > private/r2-legacy-access.sops.json
sops --decrypt private/r2-legacy-access.sops.json > private/r2-access-for-install.json
chmod 600 private/r2-access-for-install.json
```

Entschlüssele nur lokal für den Installationslauf. Veröffentliche weder die
Klartextdatei noch persönliche Sicherungsdateien. `.gitignore` schließt diese
Verzeichnisse aus; das ersetzt keine Prüfung des fertigen ZIP-Inhalts.

## Geräte vor dem Originalupgrade sichern

Für eine alte VTH-3.200-Firmware ist nur der lesende Legacy-Login vorgesehen:

```bash
python3 tools/device.py backup private/profile.json r2 --legacy-login --access private/r2-access-for-install.json --output private/r2-before-original.json
```

Für ein bereits auf SIP4.3 laufendes VTH entfällt `--legacy-login`. Bei einer
VTO verwendest du den HTTP-RPC-Pfad mit `sw` oder `ne`. Scheitert der Zugriff,
nicht durch viele PINs/Standardkennwörter probieren. Kläre zuerst Zugang und
Firmwaregeneration. Ein VDPConfig-Timeout beweist kein falsches Kennwort.

Die Sicherung umfasst `configManager.All`, Identität, Softwareversion und beim
VTH separat `VideoTalkContact`. Das Kontaktbuch gehört nicht automatisch zu
`All`. Dies ist **kein Raw-NAND-, Bootloader- oder Identitätsbackup**.

Übernimm die ausgegebene LAN-MAC und `serial_hash` in das jeweilige Profilgerät.
Kontrolliere die Zuordnung zusätzlich am physischen Anschluss. Bewahre die
Sicherung unverändert auf. Wiederhole die Sicherung nach dem Original-SIP-
Upgrade; der Konfigurationsplan wird ausschließlich aus dieser neuen Sicherung
erstellt. Alte 3.200-Tabellen werden nicht blind nach 4.3 zurückgeschrieben.

## HA vor Änderungen sichern

Erstelle ein vollständiges HA-Backup und kopiere es auf einen anderen Rechner.
Sichere außerdem den bisherigen Asterisk-custom-Ordner, die betroffenen
Custom Components, Dashboard-Ressourcen, go2rtc-Konfiguration und NGINX-
Fragmente. Notiere Versionsstände und Prüfsummen. Eine Sicherung auf demselben
Hypervisor schützt nicht gegen dessen vollständigen Verlust.
