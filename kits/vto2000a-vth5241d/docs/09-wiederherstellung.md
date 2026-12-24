# 09 — Wiederherstellung und Fehlerbehandlung

## Vor jeder Änderung

Sichere das Original-SIP-Paket, die vorhandenen Geräteeinstellungen und das
Kontaktbuch, die bisherigen HA-/PBX-Dateien und die Switchport-Konfiguration.
Halte einen Rechner mit dem getesteten Recovery-Zugang verfügbar. Bewahre
Kennwörter getrennt von öffentlichen Protokollen auf.

## Gerätekonfiguration

Ein Plan enthält `before` und `after`. Bei unerwartetem Zustand nicht denselben
Plan blind erneut anwenden. Nimm eine neue lesende Sicherung und vergleiche die
betroffenen Tabellen. Für die vom Plan veränderten Tabellen gibt es:

```bash
python3 tools/device.py restore-tables private/profile.json r2 --plan private/r2-plan.json --output private/r2-restore.json
```

Das Werkzeug akzeptiert pro Tabelle nur den geplanten Vorher- oder Nachherstand,
damit auch ein teilweise angewendeter Plan gezielt zurückgenommen werden kann.
Es überschreibt keine zwischenzeitlich anders veränderte Tabelle.

**Kontaktbuchgrenze:** `restore-tables` stellt Tabellen, nicht automatisch
hinzugefügte Kontakt-Datensätze wieder her. Die ursprünglichen Kontakte stehen
vollständig in der Sicherung. Stelle diese bei Bedarf über die Geräteverwaltung
wieder her; lösche dabei nur die konkret neu angelegten Einträge. Das Paket
erfindet keinen unbewiesenen RecordUpdater-Löschaufruf. Ein generelles `All`
ersetzen würde das Kontaktbuchproblem ohnehin nicht lösen.

## Custom-Firmware auf Original-SIP zurückführen

Die Stage enthält für jede erlaubte Partition einen `vendor-`-Stand. Für das
bereits identifizierte Gerät mit noch gültigem RAM-Nachweis:

```bash
sudo python3 tools/recovery.py private/profile.json r2 restore --stage build/firmware/vth --state private/recovery --seconds 600 --armed
```

Für VTO `sw/ne` und die VTO-Stage verwenden. `restore` darf mit ausgefallener
Geräteanwendung laufen, verlangt aber den vorhandenen an MAC/Serienhash und
Manifest gebundenen Probe-Nachweis. Ist dieser abgelaufen, nicht einfach die
Zeit in der Datei ändern. Das ist dann ein gesonderter Recovery-Fall, der einen
erneut nachgewiesenen Ziel-/Bootloaderzugang benötigt.

Wie beim Flash: READY abwarten, genau ein Gerät starten, danach Strom anlassen.
Alle vorgesehenen Transfers und der Abschlussmarker müssen vorliegen. Diese
Wiederherstellung betrifft die freigegebenen SIP-Partitionen. Bootloader,
Identität, MCU und beliebige alte 3.200-Systemstände werden damit nicht restauriert.

## HA und PBX

Bei einem Konfigurationsfehler zuerst den konkreten HA-Prüffehler lesen.
Vorherige Dateien aus deiner Sicherung zurückspielen, HA-Konfiguration prüfen,
betroffene App/Core geordnet neu starten. Transportkonfiguration erfordert
einen Asterisk-Neustart. Asterisk nicht während eines laufenden Gesprächs
neu starten. Eine Dashboardänderung allein rechtfertigt keinen Firmwareflash.

Wenn die ganze HA-Seite verschwindet, prüfe Hypervisor/HAOS-Laufzeit und
Systemstart, bevor du den Callscreen beschuldigst. Ein beobachteter Ausfall
der Referenzanlage wurde durch einen vom Nutzer bestätigten Stromverlust am
Hypervisor verursacht. Das ist kein allgemeiner Nachweis für jeden Ausfall.

## Typische Symptome

| Symptom | Nächster gezielter Check |
|---|---|
| VDPConfig „Login over time“ | Firmwaregeneration und Netzwerkzugang prüfen; PIN ist nicht automatisch Admin-Passwort |
| Custom-BIN „Invalid“, 0 % | Original-SIP und Custom-TFTP-Weg unterscheiden; Signatur nicht durch CRC ersetzbar |
| Keine TFTP-Anfrage | tatsächlicher Kaltstart, Interface, LAN-MAC, VLAN, STP/Linkfreigabe |
| SIP registriert nicht | exakte AuthID/UserID, UserEnable, Server/Realm; Passwortlänge ≤14; nach Boot Geduld |
| Ruf bricht beim Abheben ab | 180 Ringing vor parallelem Dial und SIP-Trace prüfen |
| Bild da, Ton fehlt | Echo, ICE/DTLS/RTP und beide Tonrichtungen getrennt prüfen |
| Chrome-Echo geht, App-Echo nicht | Kapitel 07: nachgewiesenen NAT-/Quellport-Sonderfall prüfen |
| Gegensprechen grau bei einem Benutzer | HA-UUID→eigener SIP-Zugang→PBX-Kontext/AOR vollständig? |
| App-Ruf nach Hintergrund verschwunden | existiert RTCSession noch; PBX-Kanäle/RTP-Timeout; WebView beendet? |
| Zwei Klingelbenachrichtigungen | verbliebene alte Automationen und neue Etagen-Pushs vergleichen |
| Falsche Torseite nach Tippen | Dashboardroute und Notification-clickAction identisch? |
| WLAN erreicht, Sprache weiter LAN | Standard-/TalkInterface und HA-Ereignisziel nach Kabelwechsel prüfen |
| Foto/Video scheitert | Kameraquelle, private Medienrechte, Speicher ≥1 GiB, VTH-Eventauth |

Ein erfolgreicher Statusaufruf ist kein Anlass, andere unbeteiligte
Hausautomationen aufzuräumen. Begrenze jede Korrektur auf den belegten Fehler.
