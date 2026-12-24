# 11 — Paketprüfung wiederholen

Die ausgeführten Prüfungen stehen in `provenance/release-tests.json`. Sie
betreffen dieses öffentliche Paket. Die historische Abnahme der privaten
Referenz und die noch nötigen Hörtests bleiben getrennt.

## Ohne Geräteverbindung

Im frisch entpackten Hauptverzeichnis:

```bash
sha256sum -c SHA256SUMS
python3 -m unittest discover -s tests -v
python3 tools/render.py examples/profile.json --output build/example-config
python3 tools/firmware.py examples/profile.json --output build/example-firmware
python3 tools/rebuild_sonia.py --output build/sonia-ui-base
```

Vergleiche die beiden Imagehashes aus `build/example-firmware/build-report.json`
mit `firmware/example/build-report.json`. Das mitgelieferte Beispielprofil muss
dieselben Images erzeugen. Das VTO-Image enthält keine Bewohnernummern; ein
geändertes Profil kann deshalb denselben VTO-Hash haben. Eine geänderte SOS-
Nummer muss dagegen den VTH-Sonia-/Imagehash ändern.

Die Python-Tests prüfen zwei unterschiedliche Profile, alle fünf HA-Zugänge,
Aufnahmeberechtigungen, Konfigurationserhalt, Partitionsgrenzen und den
Flash-Abbruchplan. Sie öffnen keine Verbindung zu Geräten. Ein Firmware-Build
prüft zusätzlich Dateisystemmetadaten und liest die erzeugten Inhalte zurück.

## Browsercode und bestehende Karten

Installiere zuerst die gebundenen Entwicklungsabhängigkeiten:

```bash
cd source/sipcore
npm ci --include=dev --ignore-scripts
npm run build
cd ../..
node tests/test-core.cjs
```

Der Core-Test prüft unter anderem abgebrochene Annahmen, Benutzerwechsel,
Medienzustände und das Wiederanzeigen beziehungsweise Freigeben einer Session.
Der Build erzeugt wegen der Größe des vorhandenen Bundles Webpack-Hinweise;
diese sind von tatsächlichen Compilerfehlern zu unterscheiden.

Für die lokale Kartenprüfung brauchst du zusätzlich Playwright 1.58.2 mit
Chromium. Installiere es außerhalb des Release-Baums, beispielsweise:

```bash
npm install --prefix /tmp/intercom-browser --ignore-scripts playwright@1.58.2
/tmp/intercom-browser/node_modules/.bin/playwright install chromium
INTERCOM_PLAYWRIGHT=/tmp/intercom-browser/node_modules/playwright node tests/test-browser.cjs build/example-config/ha
```

Mit `INTERCOM_CHROMIUM=/absoluter/pfad/zu/chrome` kannst du ein vorhandenes
Test-Chromium auswählen. Der Test startet einen lokalen HTTP-Testserver und
verwendet ein simuliertes Mikrofon. Er prüft einen einzigen SIP-Client,
die erzeugte Karte, Eingang 2, die genaue Pickup-Nummer, manuelle Fotos und
den Echo-Knopf. Es gibt dabei keine Verbindung zu HA, PBX oder Außenstation.

## Weitergabe und eigene Änderungen

`source-files.json` nennt mit `release_sha256` ausschließlich die Hashes der
veröffentlichten, bereinigten Softwaredateien. Fingerabdrücke privater
Vorstufen werden nicht mitgeliefert. Eigene
Änderungen werden nicht durch die unveränderten Download-Prüfsummen bestätigt.

Die Veröffentlichung wurde auch innerhalb komprimierter Firmware-Payloads,
ELF-Dateien, JavaScript-Source-Maps und alter komprimierter Datenblöcke auf die
bekannten privaten Kennungen und Geheimnisse geprüft. Das ist eine gezielte
Prüfung der bekannten Ausgangsdaten, keine mathematische Garantie über jeden
möglichen unbekannten Inhalt. Persönliche Profile, Backups, Aufnahmen und
Paketmitschnitte bleiben immer außerhalb des öffentlichen Archivs.
