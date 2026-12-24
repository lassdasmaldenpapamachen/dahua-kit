# 12 — Herkunft, Versionen und Weitergabe

## Entwicklungsweg

Die Referenz wurde über mehr als drei Wochen an zwei Außenstationen und drei
Innenstationen entwickelt. Die Reihenfolge der veröffentlichten Anleitung ist
der daraus abgeleitete kurze Installationsweg. Sie ist kein unbereinigtes
Terminalprotokoll. Haushaltsnamen, Rufnummern, IPs, Benutzer-IDs, MACs,
Seriennummern, Tokens und Aufnahmen wurden nicht als Beispielwerte übernommen.

Die öffentliche Beispieltabelle beginnt bei 1001. Neu festgelegte öffentliche
Erststartkennwörter sind in README.md genannt. Vorhandene Gerätepasswörter
werden dadurch nicht zurückgesetzt. Zwischen Entwicklungsreferenz und neuem
öffentlichem Profil besteht eine eigene Offline-Prüfgrenze.

## Quellen

- Ausgangspunkt der Diskussion: [IP-Phone-Forum, Seite 14](https://www.ip-phone-forum.de/threads/dahua-vto2000a-baugleich-mit-goliath-sprache-abstellen-custom-fimware.295112/page-14).
  Die Seite war beim Erstellen nicht vollständig direkt abrufbar; öffentlich
  indexierte Ausschnitte und weitere Threadseiten waren zugänglich. Das Paket
  behauptet keine vollständige Auswertung aller dortigen Beiträge.
- Frühere Firmwarewerkzeuge und Hintergrund: [BotoX/Dahua-Firmware-Mod-Kit](https://github.com/BotoX/Dahua-Firmware-Mod-Kit).
- SIP Core: [TECH7Fox/sipcore-hass-integration](https://github.com/TECH7Fox/sipcore-hass-integration), MIT-Lizenz separat beigefügt.
- [Asterisk-App](https://github.com/TECH7Fox/asterisk-hass-addons), [WebRTC Camera](https://github.com/AlexxIT/WebRTC), [go2rtc](https://github.com/AlexxIT/go2rtc).
- [Asterisk 22 PJSIP_DIAL_CONTACTS](https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/PJSIP_DIAL_CONTACTS/).
- Home-Assistant-, Tailscale- und Cloudflare-Quellen stehen neben den jeweiligen
  Konfigurationsschritten in Kapitel 06/07.

Die Quellen dienen der Einordnung und versionsbezogenen API-Prüfung. Das
Archiv enthält keine Kopie des gesamten Forenthreads.

## Versionsbindung

| Bestandteil | Referenz |
|---|---|
| VTH SIP | 4.300.0000000.5.R / 20211126 |
| VTO SIP | 4.300.0000002.0.R / 20210722, 16M |
| VDPConfig | 1.8.4.0, externes Windows-Werkzeug |
| HA Core | 2026.12.0 |
| Asterisk / App | 22.11 / 6.4 |
| SIP Core | Quellen 5.1.2, interne package.json 5.1.1, lokale Anpassungen |
| WebRTC Camera / go2rtc | 3.6.1 / 1.9.9 |
| NGINX SSL Proxy | 4.5.1 |
| Tailscale-App beim NAT-Befund | 0.30.7 |
| Legacy-Dateisystemwerkzeug | SquashFS tools 3.2, erzeugt hier SquashFS 3.1 |

Aktuelle Hersteller-/App-Versionen können abweichen. Pinning ist hier ein
Reproduzierbarkeitsnachweis, keine Empfehlung, Sicherheitsupdates dauerhaft
zu ignorieren. Prüfe Updates zunächst getrennt und wiederhole relevante Tests.

## Lizenzen und Binärdateien

SIP-Core-Lizenz und Bundle-Dritthinweise liegen unter LICENSES bzw. beim Bundle.
Der historische SquashFS-Quellcode enthält seine Urheberhinweise; GPL-2-Text
liegt bei. Die kleinen Kompatibilitätsänderungen sind `sys/sysmacros.h`,
`-fcommon`, explizite Rückgabetypen und SOURCE_DATE_EPOCH für den Buildzeitpunkt.

Die Herstellerimages und daraus abgeleitete Binärteile bleiben Hersteller-
Software. Dieses Projekt erklärt sie nicht durch ein pauschales MIT-Label zu
eigener Software und behauptet keine erhaltene Weitergabelizenz des Herstellers.
Das ZIP ist zunächst ein lokales Veröffentlichungspaket. Vor einem öffentlichen
Upload sind Rechte an Hersteller-Binärdateien, Stimmen-/Grafikmaterial und die
Anhangregeln des Forums getrennt zu klären. Der technische Aufbau ist auch mit
separat beschafften, hashgleichen Herstellerdateien nachvollziehbar.

`provenance/source-files.json` nennt mit `release_sha256` den endgültigen
öffentlichen Stand der exportierten Softwaredateien. Hashes privater
Vorstufen werden nicht veröffentlicht. `firmware/inputs/manifest.json` bindet
die überprüften Hersteller- und Basisimages.
`provenance/release-tests.json` nennt die tatsächlich ausgeführten Pakettests.
Kein Testbericht enthält private Aufnahmen oder Gerätezugänge.
