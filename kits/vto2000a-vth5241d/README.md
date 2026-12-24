# Dahua/Goliath: native SIP-Gegensprechanlage mit Home Assistant

> **Git-Checkout des Referenzpakets.** Die folgenden Paketangaben beziehen sich
> auf den vollständigen Download 1.0.1. Große Firmwareinputs und Beispiel-Stages
> sind hier bewusst nicht enthalten. Verwende für die Installation den
> [vollständigen Release-Download](../../docs/downloads.md). Führe Paketbefehle
> in dessen entpacktem Hauptverzeichnis aus. Die ursprüngliche Dateiliste liegt
> nur als historischer Beleg unter `provenance/original-package-SHA256SUMS`;
> sie ist keine Integritätsliste dieses neu gegliederten Git-Checkouts.

Referenzpaket 1.0.1, Stand 9. Dezember 2026. Deutsch. Einstieg für KI-Agenten: [AGENTS.md](AGENTS.md).

Du bekommst angepasste VTH-Oberflächen, deutsche VTO-Ansagen, SIP-Telefonie,
Livevideo und eine Anrufansicht in Home Assistant. Fotos und Videoclips lassen
sich vom Handy und von der Innenstation auf HA speichern. Eine zusätzliche
IP-Kamera kannst du am VTH anzeigen. Für unterwegs nutzt du Tailscale und HTTPS
unter deiner eigenen Domain.

**Die ausdrücklich abgedeckten Geräte sind VTO2000A Hardware 1.00 und VTH5241D
Hardware 1.10, jeweils dm365.** Modellähnlichkeit oder ein Goliath-Aufkleber allein
reichen nicht. S2, Android-VTH und andere Platinen sind nicht freigegeben.

Das Paket trennt drei Nachweise: Die private Referenzanlage wurde betrieben und
in Teilen praktisch abgenommen. Die öffentliche Personalisierung wird offline
geprüft. Deine eigene Installation benötigt die [Abnahmetests](docs/08-abnahme.md).
Ein erfolgreicher Build ersetzt keinen Hörtest.

Die ausgeführten automatischen Prüfungen stehen in
[`provenance/release-tests.json`](provenance/release-tests.json).
Du kannst sie mit [Kapitel 11](docs/11-paketpruefung.md) selbst wiederholen.

Die zusätzliche [Datenschutzprüfung](provenance/privacy-review.json) dokumentiert
die Korrektur eines verbliebenen Ortslabels und den erweiterten Prüfungsumfang
der Revision 1.0.1.

## Was du herunterlädst

Das Archiv `intercom-rebuild-kit-1.0.1.zip` enthält diesen Verzeichnisbaum:

| Verzeichnis | Inhalt |
|---|---|
| `firmware/inputs` | Gehashte Original-SIP-Pakete und angepasste Ausgangsbilder |
| `firmware/example` | Fertige Beispielimages, zulässige Flash-Partitionen und Build-Nachweis |
| `tools` | Profilassistent, Offline-Builder, RPC-Sicherung, Konfigurationsplan und begrenzter TFTP-Installer |
| `templates` | Native Einstellungen, Asterisk, HA-Integration, Karten und SIP Core |
| `source` | SIP-Core-Quellcode und der benötigte alte SquashFS-Builder |
| `docs` | Installationshandbuch, Wiederherstellung, Tests und Agentenprotokoll |
| `provenance` | Herkunft, Prüfsummen und tatsächlicher Prüfstatus |
| `FORUMPOST.md` | Fertiger Beitragsentwurf; noch nicht veröffentlicht |

`SHA256SUMS` sichert den Inhalt. Die äußere ZIP-Prüfsumme steht zusätzlich neben
dem Download. Keine Hausaufnahmen, privaten Konten, Seriennummern oder alten
Zugangsdaten gehören zu diesem Paket.

## Öffentliche Erststartwerte

Diese Werte sind absichtlich gemeinsam und öffentlich. Du kannst sie zum
Erststart verwenden. Du setzt die Geräte-Administratorkennwörter über deren
Initialisierung/Verwaltung; das Firmwareimage ändert ein vorhandenes Kennwort
**nicht** automatisch.

| Zweck | Benutzer | Kennwort/Nummer |
|---|---|---|
| Geräteadministrator, Beispiel für VTO/VTH-Netzwerkzugriff | `admin` | `Intercom2026!` |
| Native und Browser-SIP-Anmeldung | jeweilige generierte SIP-ID | `Intercom2026` |
| Asterisk Manager Interface | `intercom` | `IntercomAMI2026!` |
| Projekt-PIN-Literal im unveränderten VTH-Programm | getrennt vom Netzwerkadministrator | `888888`; kein Versprechen für bereits konfigurierte Geräte |
| Räume | R1, R2, R3 | `1001`, `1002`, `1003` |
| Eingänge | Eingang 1, Eingang 2 | `2001`, `2002` |
| Hausruf / SOS | alle berechtigten Gegenstellen | `1099` / `1098` |
| Echo / interner Pickup | Browser-Audiotest / laufender Ruf | `*990` / dynamisch `*991<Linkedid>` |

Die Projekt-PIN, das Netzwerk-Administratorkennwort und das SIP-Kennwort sind
drei verschiedene Dinge. Dieses Paket kennt dein bisheriges Gerätekennwort
nicht. Bei abgewiesener Anmeldung hältst du an und klärst den vorhandenen Zugang.

Nach dem Ersttest ersetzt du die öffentlichen Kennwörter zusammenhängend in
Profil, PBX, Geräten und HA. Insbesondere erlauben gemeinsame SIP-Kennwörter
keine Trennung gegen einen Benutzer, der sich absichtlich als andere SIP-ID
anmeldet. Die getrennten HA-Konten und Etagenrechte ersetzen diese Rotation nicht.

## Der kürzeste nachvollziehbare Weg

1. [Hardware, Stromversorgung und Netz prüfen](docs/01-architektur.md).
2. [Werkzeuge vorbereiten, Profil ausfüllen und sichern](docs/02-vorbereitung.md).
3. [Original-SIP-Firmware, RAM-Test und Custom-Flash](docs/03-flash.md), immer nur ein Gerät.
4. [Namen, SIP, Kontakte, SOS, WLAN und Kamera konfigurieren](docs/05-native-konfiguration.md).
5. [Asterisk, Home Assistant und Anrufkarte einrichten](docs/06-home-assistant.md).
6. [HTTPS, Cloudflare-DNS und Tailscale ergänzen](docs/07-fernzugriff.md).
7. [Alle Rufwege praktisch abnehmen](docs/08-abnahme.md) und [Wiederherstellung prüfen](docs/09-wiederherstellung.md).

Du musst nicht die mehrwöchige Entwicklungsgeschichte wiederholen. Die Anleitung
enthält den erfolgreichen Weg und nennt Fehlversuche nur dort, wo sie dich vor
einem unnötigen Umweg bewahren.

## Profil und Offline-Bau

Auf einem Linux-Rechner, im entpackten Hauptverzeichnis:

```bash
python3 tools/wizard.py --output private/profile.json
python3 tools/render.py private/profile.json --output build/config
python3 tools/firmware.py private/profile.json --output build/firmware
python3 -m unittest discover -s tests -v
```

Diese vier Befehle verändern keine Geräte. Die Beispiel-HA-UUIDs bestehen nur
aus wiederholten Ziffern. Ersetze sie durch die internen IDs deiner vorhandenen
HA-Benutzer, bevor du installierst. Der Assistent fragt Werte einmal ab und
speichert sie mit Dateimodus 0600. Bei erneutem Aufruf schlägt er sie wieder vor.

Version 1 bildet bewusst die Referenz mit **zwei Eingängen, drei Innenstationen
und fünf Benutzerplätzen** ab: zwei Personen in R1, zwei in R2, eine in R3.
Namen, Nummern, IPs, Kontakttexte, Gerätetitel und SOS-Nummer sind parametrierbar.
Eine andere Anzahl ist eine Rufplanänderung mit erneuter Prüfung; leere oder
doppelte Benutzer-IDs sind kein unterstützter Ersatz für unbenutzte Plätze.

Namen und Kontakte kommen aus demselben Profil wie das Image. Technisch werden
sie nach dem Flash in die persistente Gerätekonfiguration geschrieben. Die
SOS-Nummer wird zusätzlich in das native VTH-Programm gepatcht. Deshalb gehören
Firmware und generierte Konfiguration immer als Paar zusammen.

## Grenzen des Pakets

- Ein SIP-Kontakt `Avail` beweist weder Lautsprecher noch Mikrofon.
- Die Anrufansicht läuft in HA/WebView. Sie ist kein nativer Android-Telefonie-
  oder iOS-CallKit-Ersatz. Ein angehaltener oder zerstörter WebView kann kein
  dauerhaftes Hintergrundgespräch garantieren.
- Aufnahmen verwenden den konfigurierten Kamera-/VTO-Stream. Sie sind keine
  zugesicherte Mischung beider SIP-Gesprächsrichtungen.
- Tür-/Torrelays und vorhandene Hausautomationen sind installationsabhängig.
  Die Karte ruft klar benannte HA-Skripte auf; deren tatsächliche Relaiszuordnung
  prüfst du gesondert.
- Hersteller-Binärdateien sind keine offen lizenzierte Neuentwicklung. Siehe
  [Herkunft und Rechtehinweise](docs/12-herkunft.md).
