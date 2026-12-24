# 06 — Asterisk, HAOS, Video und Anrufansicht

## Referenzstände und Abhängigkeiten

Die Quelle lief mit HA Core 2026.12.0, Asterisk 22.11, Asterisk-App/Add-on 6.4,
WebRTC Camera 3.6.1 und go2rtc 1.9.9. SIP Core basiert auf Quellstand 5.1.2;
das Upstream-package.json meldet intern 5.1.1. JsSIP und weitere JavaScript-
Abhängigkeiten sind über package-lock.json gebunden.

Der HA-Backendcode verwendet die WebSocket-Schema-API dieses HA-Stands
einschließlich `probatio`. Eine ältere HA-Version ist nicht durch bloßes
Kopieren kompatibel. Prüfe Versionswechsel und führe die Tests erneut aus.
Das ist keine Behauptung, dass beliebige zukünftige Releases unverändert laufen.

Installiere die [TECH7Fox-Asterisk-App](https://github.com/TECH7Fox/asterisk-hass-addons)
und [WebRTC Camera 3.6.1](https://github.com/AlexxIT/WebRTC/releases/tag/v3.6.1).
SIP Core und `jarvis_intercom` werden aus diesem Paket installiert, damit die
angepassten Zugriffs- und Lebenszykluspfade erhalten bleiben. Ein automatisches
HACS-Update auf einen anderen SIP-Core-Stand könnte diese Änderungen ersetzen.

## Asterisk einrichten

1. Vollständiges HA- und Asterisk-Backup erstellen.
2. Asterisk-App installieren. Automatisch erzeugte Nebenstellen (`auto_add`)
   ausschalten; die Geräte und Browser bekommen explizite Identitäten.
3. Einmal starten, damit die App ihre Verzeichnisse anlegt. Tatsächlichen
   App-Slug und den Ordner unter `/addon_configs` feststellen. In der
   Referenz hieß er `3e533915_asterisk`; andere Installationen können einen
   anderen Präfix haben. Nicht auf den Beispiel-Slug verlassen.
4. App stoppen. Den Inhalt von `build/config/pbx/` als einzelne Dateien in
   `<ASTERISK_ADDON_CONFIG>/asterisk/custom/` kopieren. Vorhandene Telefonie
   nicht ohne Vergleich überschreiben. Diese Referenz ist ein eigener PBX-Rufplan.
5. Unter `/config/.cache/jarvis-voicemail/prompts/` die mitgelieferte
   `msg_tip.wav` ablegen. Die Asterisk-App muss denselben HA-Konfigurationsbaum
   als `/homeassistant` sehen. Diesen Mount praktisch prüfen.
6. App starten. In der Asterisk-Konsole `core show version`,
   `module show like res_pjsip`, `http show status`, `pjsip show endpoints`,
   `pjsip show contacts` und `dialplan show jarvis-door` prüfen.

Die individuelle Anpassung über den custom-Ordner ist der dokumentierte
[Asterisk-App-Mechanismus](https://github.com/TECH7Fox/asterisk-hass-addons/blob/main/asterisk/DOCS.md).
Das Paket bindet native SIP-Signalisierung an die HA-LAN-IP und begrenzt native
Endpunkte zusätzlich auf ihre LAN-/WLAN-Adressen. AMI lauscht auf Loopback;
der HA-Ereignisbenutzer erhält lesende `call,user,reporting`-Rechte. Er bekommt
keine Originate-/Command-Berechtigung. Prüfe, dass HA Core und Asterisk in
deiner HAOS-Topologie denselben Loopback erreichen; andernfalls die konkrete
interne Bindung und ACL kontrolliert anpassen.

Transportänderungen benötigen einen vollständigen App-Neustart. Ein
`dialplan reload` allein ändert keine Netzwerkbindung.

## Dateien für Home Assistant

Kopiere aus `build/config/ha/` gezielt:

| Quelle | Ziel auf HA |
|---|---|
| `custom_components/jarvis_intercom` | `/config/custom_components/jarvis_intercom` |
| `custom_components/sip_core` | `/config/custom_components/sip_core` |
| `www/jarvis` | `/config/www/jarvis` |
| `jarvis_intercom.yaml` | `/config/jarvis_intercom.yaml`, privat |
| `jarvis-sip-pilot/browser-config.json` | private Referenz für SIP-Core-Optionen |
| `go2rtc.yaml` | vorhandene `/config/go2rtc.yaml` um die zwei Streams ergänzen |
| `intercom-dashboard.yaml` | `/config/intercom-dashboard.yaml` |
| `.cache/jarvis-voicemail/prompts/msg_tip.wav` | gleicher relativer Pfad unter `/config` |

`configuration.fragment.yaml` ist ein **Merge-Fragment**. Füge
`jarvis_intercom: !include jarvis_intercom.yaml` hinzu und integriere den
Lovelace-Dashboardeintrag in vorhandene gleichnamige Schlüssel. Ersetze nie
eine gesamte bestehende `configuration.yaml` durch das Fragment.

Führe die HA-Konfigurationsprüfung aus. Danach HA Core neu starten. Im Protokoll
dürfen weder Import-/Schemafehler noch AMI-/VTH-Anmeldefehler stehen.

## SIP Core pro Benutzer aktivieren

Unter Einstellungen → Geräte & Dienste die lokale Integration **SIP Core**
hinzufügen. In ihren Optionen das generierte Objekt aus
`browser-config.json` als `sip_config` einsetzen. Diese Datei wird nicht
automatisch nur durch ihre Existenz eingelesen: Die Integration benutzt ihre
HA-Config-Entry-Optionen. Füge das Objekt über den offiziellen Optionsdialog ein.

Prüfe für **jeden** der fünf HA-Benutzer:

- die interne UUID ist exakt zugeordnet;
- der authentifizierte Abruf `/api/sip-core/config` enthält genau seine eigene
  SIP-Identität;
- das zugehörige Asterisk-AOR registriert sich;
- `*990` liefert hörbares Echo;
- eine fremde Etage kann nicht abgeholt werden.

Öffne für den Echo-Test den Tab **Audiotest** im bereitgestellten Dashboard
(`/intercom-gates/audio-test`). Tippe **Echo testen**, erlaube den Mikrofonzugriff
und sprich etwa 20 Sekunden. Du musst deine eigene Stimme hören. Tippe dieselbe
Karte zum Auflegen erneut an. Sie wählt `*990`; keine Außenstation klingelt.
Wiederhole den Test zuerst im lokalen HTTPS-Zugang, danach über Tailscale.

Die Bewohnerzuordnung steht sowohl in SIP Core als auch im Intercom-Backend.
Ein zusätzliches HA-Konto ohne SIP-Zuordnung bleibt mit Absicht ohne
Telefoniezugang. Das war die Ursache eines grauen Gegensprechen-Buttons in der
Referenzentwicklung; alle vorhandenen Bewohner wurden danach vollständig provisioniert.

## Kameras und Sensoren

Die beiden go2rtc-Streams heißen stabil `gate_southwest` und `gate_northeast`.
Ihre Anzeigenamen sind unabhängig davon profilierbar. Die RTSP-URLs enthalten
Gerätezugangsdaten und bleiben in der privaten go2rtc-Konfiguration.

Lege über die offizielle HA-Integration **Generic Camera** zwei Kamera-Entities
mit den Streamquellen an. Stelle die Entity-IDs auf `camera.gate_southwest`
und `camera.gate_northeast`. Prüfe, dass HA aus beiden Quellen echte Bilder
und einen kurzen Videostream beziehen kann. Das Backend nutzt
`async_get_stream_source` dieser Entities für die Aufnahme.

Die Referenz nutzt zusätzlich die Custom Integration `dahua_vto` mit den
Sensoren `sensor.gate_southwest` und `sensor.gate_northeast`, Zustand `OK`.
Dieser Zustandsvertrag wird von den Toröffner-Tasten der Karte verwendet.
Wenn du diese Integration bereits hast, behalte ihre Eventquelle und entferne
nur alte Benachrichtigungsautomationen nach Vergleich. Für reine Telefonie,
Kamerabild und AMI-Anruferfassung ist ein erfundener `OK`-Sensor nicht nötig;
fehlende Sensor-/Relaisbindungen lassen die Toröffner-Tasten gesperrt.

Die Relais-Skripte heißen `script.gate_sw_tuer_open`, `script.gate_sw_tor_open`,
`script.gate_ne_tuer_open` und `script.gate_ne_tor_open`. Verbinde sie mit deinen
tatsächlich verifizierten Tor-/Türaktionen. Das Paket liefert absichtlich
keinen geratenen Relaiskanal. Einen Empfangs-/SIP-Test führst du ohne Toröffnung durch.

## Dashboard und Callscreen

Registriere `/local/jarvis/intercom-card.js` als JavaScript-Modulressource.
SIP Core registriert seine eigene Ressource. WebRTC Camera muss ebenfalls
geladen sein. HA dokumentiert [Modulressourcen](https://developers.home-assistant.io/docs/frontend/custom-ui/registering-resources/)
und [Custom Cards](https://developers.home-assistant.io/docs/frontend/custom-ui/custom-card/).
Dateien unter `/local` sind öffentlich abrufbar; dort liegen keine Kennwörter.

Die neue Seite lautet `/intercom-gates/security-gates`. Der mobile Push-Link
zeigt genau dorthin. Ein Eingangsruf öffnet die große Videoansicht; **Annehmen**
verbindet erst nach dem Tippen. **Ablehnen/Auflegen**, **Stumm**, Ausblenden,
Foto und Video sind integriert. Die Karte tauscht während des Gesprächs den
Gegensprechen-Button gegen Auflegen und Stumm.

Bei Rückkehr aus dem Hintergrund wird eine noch vorhandene Session wieder
angezeigt. Wenn Android die WebView zerstört hat, kann der Browser sie nicht
zurückholen. Die PBX begrenzt verwaiste Browser-Medienpfade über
`rtp_timeout=30` und `rtp_timeout_hold=30`. Prüfe den tatsächlichen Effekt am Handy.

## Benachrichtigungen und Medien

`mobile_notifications` ordnet vorhandene Companion-Dienste Etagen zu.
Erfolgreiches Annehmen räumt die Klingelbenachrichtigung auf. Abgelaufene Rufe
werden als verpasst behandelt. Alte Tor-Push-Automationen nach Inventur gezielt
deaktivieren/entfernen, sonst kannst du beide Meldungen erhalten. Die Eventquelle
oder Torlogik dabei nicht pauschal löschen.

Fotos und Videoclips liegen privat unter `/config/.cache/jarvis-intercom-media`.
App-Aufnahmen tragen in der gespeicherten Datei-ID mobile plus Benutzer;
native VTH-Aufnahmen erhalten diese mobile Kennzeichnung nicht. Der Download
behält diese ID bei. Der geschützte Verlauf zeigt im eigenständigen Paket
sowohl Anrufe als auch manuelle Fotos/Videos. Nicht pauschal jede historische
Datei ohne Präfix als bewiesene VTH-Aufnahme umetikettieren.

Die Aufnahme ist eine Aufzeichnung des Kamera-/VTO-Streams. Sie verspricht
keinen beidseitigen SIP-Mitschnitt. VTH-Aufnahmebefehle kommen über eine
authentifizierte TCP5000-Ereignisverbindung; die Geräteidentität und Etage
werden im Backend festgelegt. Prüfe Foto, Video-Start/Stop und Rückmeldung
jeweils einmal auf jeder Innenstation.
