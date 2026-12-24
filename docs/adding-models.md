# Weitere Modelle oder Firmware aufnehmen

## Ordnerregeln

```text
devices/
  vto/<MODELL>/hw-<REVISION>-<PLATTFORM>/
    README.md
    device.json
    firmware.json
  vth/<MODELL>/hw-<REVISION>-<PLATTFORM>/
    README.md
    device.json
    firmware.json
```

Modellnamen werden wie vom Hersteller geschrieben. Die Variantenordner sind
eindeutig. Ist die Hardwareidentität unbekannt, bleibt die Anfrage zunächst ein
Issue; ein erfundener Hardwarestand wird nicht zum Katalogeintrag.

## Schritt für Schritt

1. Issue mit Modell, Hardwarestand, Plattform und vorhandener Firmware eröffnen.
   Private Seriennummern und Zugangsdaten nicht beifügen.
2. Ursprung, unveränderten Dateinamen, Region/Sprache, Größe, SHA256 sowie
   Weitergabestatus der Firmware dokumentieren. Kryptografischen Schutz nicht umgehen.
3. Vorhandene Variante wiederverwenden, falls ihre Identität exakt passt.
   Andernfalls eigenen Variantenordner anlegen; keine fremden Flashanweisungen kopieren.
4. `device.json` mit Status `candidate` und `firmware.json` mit konkreten
   Versions-/Dateiinformationen erstellen. Downloadlink bleibt bis Veröffentlichung leer.
5. Passende Hersteller-Installationswege, Voraussetzungen und Grenzen dokumentieren.
6. Automatische Prüfung und praktische Geräteprüfung getrennt belegen.
   Für Custom-Firmware auch Wiederherstellung und tatsächlich getestete Funktionen angeben.
7. Nur bestätigte Kombinationen einem `kits/`-Paket zuordnen. Ein Firmwarekatalog-
   Eintrag allein bestätigt weder unseren HA-Adapter noch die VTH-Kompatibilität.
8. Katalog aktualisieren, `python3 tools/check-catalog.py` ausführen und Pull Request erstellen.
9. Nach Review ein Release mit modellbezogenen Assets und Hashes vorbereiten.
   Erst nach Upload den tatsächlichen Downloadlink im Katalog ergänzen.

## Mindestinformationen

`device.json`: stabile ID, Typ, Modell, Hardware, Plattform, Prüfstatus,
README-Pfad, Firmwarekatalog und vorhandene Installationspakete.

`firmware.json`: Herstellerbasis und Custom-Ausgaben getrennt; Version,
Dateiname, SHA256, Herkunft, Sprache/Region, Paketbezug, Prüf- und Weitergabestatus.
Ein Release darf mehrere Varianten enthalten, muss sie aber eindeutig zuordnen.

Die Schema-Version ist zunächst 1. Die vorhandenen JSON-Dateien dienen als
kleine lesbare Vorlage. Für den Katalog ist keine Pluginarchitektur erforderlich.

## Statusbegriffe

| Wert | Aussage |
|---|---|
| `candidate` | Angaben erfasst; noch keine Gerätefreigabe |
| `reference_deployed` | Eine genau bezeichnete Entwicklungsreferenz wurde betrieben |
| `offline_verified` | Öffentliche Dateien/Bau geprüft; keine physische Zusage |
| `physical_verified` | Genau dieser veröffentlichte Build wurde am passenden Gerät praktisch geprüft |
| `pending` | Der jeweilige Nachweis oder die Freigabe steht aus |

Ein praktischer Befund nennt Buildhash, Modell/Hardware, Softwareversion,
Prüfdatum und getestete Funktionen. Die personenbezogenen Gerätedaten bleiben lokal.
