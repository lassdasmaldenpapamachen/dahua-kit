# 01 — Geräte, Strom und Datenwege

## Verbindlicher Gerätebereich

| Rolle | Modell | Hardware | CPU | SIP-Basis |
|---|---|---|---|---|
| Außenstation | VTO2000A | 1.00 | dm365 | 4.300.0000002.0.R, 20210722, 16M |
| Innenstation | VTH5241D | 1.10 | dm365 | 4.300.0000000.5.R, 20211126 |

Lies diese Werte über die Geräteverwaltung oder authentifiziertes RPC aus.
Ein Paket kann im Hersteller-Installskript weitere Modelle nennen. Daraus
folgt keine Freigabe für diese Modifikation. Gehäuse, Produktname und alter
Goliath-/Avaloid-Aufkleber ersetzen die Hardwareabfrage nicht.

## Versorgung

Du brauchst beim Flash eine stabile Versorgung und Ethernet. PoE macht den
gezielten Kaltstart bequem, **wenn Spannung, Polarität und PoE-Verfahren zum
konkreten Gerät passen**. Die erprobte Außenstation verwendete passives 24-V-PoE.
Das ist nicht gleichbedeutend mit automatischem IEEE-802.3af/at-PoE. Verwende
den passenden Herstelleradapter oder eine anhand Typenschild und Handbuch
bestätigte Versorgung. Dieses Paket nennt keine universelle Pinbelegung.

Mit externer Versorgung bleibt LAN eingesteckt. Trenne ausschließlich die
Versorgung des angesprochenen Geräts etwa fünf Sekunden. Ein PoE-Portrestart
bewirkt bei einem parallel per Trafo versorgten VTH keinen Neustart.
Schalte nie gleichzeitig zwei Geräte im Recovery-Netz ein. Während Flash-
Schreibvorgängen bleibt der Strom an.

## Architektur

```mermaid
flowchart LR
  VTO[2 native VTO] <-->|SIP + RTP im LAN| PBX[Asterisk auf HAOS]
  VTH[3 native VTH] <-->|SIP + RTP im LAN| PBX
  APP[HA-App oder Browser] <-->|WSS über HTTPS| TLS[NGINX auf HAOS]
  TLS <-->|WS intern| PBX
  APP <-->|SRTP direkt über Tailscale| PBX
  VTO -->|RTSP| VIDEO[go2rtc / WebRTC Camera]
  VIDEO -->|Video über HA| APP
  PBX -->|AMI-Ereignisse| HA[HA Intercom-Integration]
  VTH <-->|authentifizierte Medienereignisse| HA
  HA --> MEDIA[private Fotos / Videoclips / Nachrichten]
  DNS[Cloudflare DNS] -. Name zeigt auf private Adresse .-> TLS
```

Die VTH zeigt die modifizierte **native** Oberfläche. Sie rendert keine HA-Webseite.
Die HA-Anrufansicht ist ein eigenständiges Web-Frontend. SIP-Audio und
Kameravideo benutzen unterschiedliche Verbindungen. Ein Bild beweist kein Audio.

## Beispielnetz und Rufnummern

| Zweck | LAN | WLAN, falls später benutzt | Rufnummer |
|---|---|---|---|
| HAOS | 192.168.50.10 | — | PBX |
| Eingang 1 | 192.168.50.70 | — | 2001 |
| Eingang 2 | 192.168.50.71 | — | 2002 |
| R1 | 192.168.50.75 | — | 1001 |
| R2 | 192.168.50.76 | 192.168.50.78 | 1002 |
| R3 | 192.168.50.77 | 192.168.50.79 | 1003 |

Reserviere LAN und WLAN nach ihren **unterschiedlichen MAC-Adressen**. Prüfe
über die Seriennummer, ob zwei Suchergebnisse dasselbe Gerät sind. Die
Seriennummer bleibt privat; Werkzeuge speichern zusätzlich einen kurzen Hash
zur Identitätsbindung. Adressen vor Vergabe auf Konflikte prüfen.

## Erforderliche Verbindungen

| Quelle → Ziel | Port | Zweck |
|---|---|---|
| VTO/VTH → HAOS | UDP 5060 | native SIP-Registrierung |
| HAOS ↔ VTO/VTH | UDP, SDP-ausgehandelt | native Medien; PBX 10000–10199 |
| Mobilgerät → HAOS | TCP 443 | HA, HTTPS und SIP-WebSocket |
| Mobilgerät ↔ HAOS über Tailscale | UDP 10000–10199 auf PBX-Seite | ICE/DTLS/SRTP |
| HAOS → VTO / optionale Kamera | TCP 554 | RTSP |
| HAOS → VTH | TCP 5000 | authentifizierte native Ereignisse |
| Verwaltung → VTO | TCP 80, im Verwaltungsnetz | native HTTP-RPC |
| HA intern → Asterisk | TCP 5038, Loopback | AMI |
| NGINX intern → Asterisk | TCP 8088, 172.30.32.1 | WebSocket-Upstream |
| Recovery-Ziel → Linux-Host | UDP 69, 5002 und TFTP-Transferports | begrenzter Bootloader-Lauf |

Die Bootloader-Adressen 192.168.1.108, 192.168.1.1 und 192.168.254.254 sind
protokollspezifische Recovery-Adressen. Ersetze sie nicht durch deine normalen
Geräteadressen. Der Recovery-Host muss im selben Ethernet-Segment sein.
