# 05 — SIP, Namen, Kontakte, SOS, WLAN und Kamera

## Frische SIP-Sicherung und Plan

Die Geräte müssen bereits die exakt passende SIP4.3-Version aus Kapitel 01
melden. Stelle ihre vorgesehenen LAN-Adressen zunächst über die reguläre
Geräteverwaltung/DHCP-Reservierung her. Der allgemeine Provisionierer verschiebt
die LAN-Adresse nicht während einer Konfigurationssitzung.

```bash
python3 tools/device.py backup private/profile.json r2 --output private/r2-sip-before.json
python3 tools/device.py plan private/profile.json r2 --backup private/r2-sip-before.json --output private/r2-plan.json
```

Prüfe den Plan lokal. Er enthält Zugangsdaten und gehört nicht ins Forum oder
in den Chat. `before` und `after` zeigen nur die geplanten Tabellen. MAC und
Serienhash müssen zum Profil passen. Der Plan ändert insbesondere:

| Tabelle | Zweck |
|---|---|
| `General.MachineName` | nativer Titel der jeweiligen Innen-/Außenstation |
| `SIP` | AuthID, UserID, Kennwort, Server/Proxy, Realm `VDP`, aktivierter Benutzer |
| `VTHNumberInfo` | ShortNumber, passende Suffixe von Middle/VirtualNumber, Main/SubNumber |
| `VTOInfo.Vto00/Vto01` | beide Eingänge, IP, Name, Nummer und deren Netzwerkzugang |
| `VTOCall` / `VTOBasicInfo` | eigene Außennummer und kurze Wahlziele |
| `VTOModuleLayout` | erprobtes Vier-Tasten-Modul mit drei Bewohnern plus Hausruf |
| Audio-/Encode-/Talkback-Tabellen | Referenzwerte der funktionierenden SIP-Konfiguration |
| `NTP` / `SyncVTOTime` | gemeinsamer NTP-Server; VTH synchronisiert nicht konkurrierend von VTO |
| `VideoTalkContact` | separates Kontaktbuch mit den drei Bewohnernamen und Hausanruf |

Wende den geprüften Plan an:

```bash
python3 tools/device.py apply private/profile.json r2 --plan private/r2-plan.json --output private/r2-apply.json
python3 tools/device.py backup private/profile.json r2 --output private/r2-sip-after.json
```

Wiederhole das für r1, r3, sw und ne, jeweils mit eigenem Vorher-Backup und
Plan. Vor dem ersten Schreibzugriff wird der erwartete Ausgangszustand erneut
geprüft. Jede geschriebene Tabelle wird direkt zurückgelesen. Kontaktupdates
verwenden den separaten `RecordUpdater` mit äußerem `recno`. Es gibt kein
datenbankweites Löschen. Mehr als vier vorhandene Kontakte stoppen den Plan,
damit zusätzliche Ziele nicht unbemerkt überschrieben werden.

## Klingeltasten und Anrufverhalten

Das unterstützte Modul liefert als Datenstruktur:

```json
[[["1003"],["1002","1001","1099"],["Card"]],[null,null,null],null]
```

Das ist die gespeicherte Herstellerstruktur, keine universelle Aussage über
eine aufgedruckte Reihenfolge von oben nach unten. Drücke bei der Abnahme jede
physische Taste einzeln und protokolliere ihr tatsächliches Ziel. Bei anderer
Modulstruktur hält der Plan an, statt die Form blind umzuschreiben.

Asterisk ruft die native Innenstation und die zum Raum gehörenden App-Konten
parallel. Die erste Annahme verbindet; die übrigen Zweige werden abgebrochen.
Der Hausruf adressiert alle Räume. Ein rufendes natives Gerät wird nicht
zurückgerufen. Ein explizites SIP `180 Ringing` vor `Dial` gehört zum
funktionierenden Ablauf und darf nicht als überflüssig entfernt werden.

Die native SOS-Taste wählt im Beispiel **1098**. Asterisk akzeptiert diese Route
nur von den konfigurierten nativen VTH-Endpunkten und ruft die übrigen
Innenstationen und App-Ziele. Dies ist ein interner Hilferuf, kein öffentlicher
Notrufdienst. Der SOS-Literalpatch und der Rufplan müssen dieselbe Zahl tragen.

## WLAN vorbereiten, ohne LAN voreilig abzuziehen

R2 und R3 können separate WLAN-Reservierungen erhalten. Lies die MAC von
`Network.eth2.PhysicalAddress` aus der privaten Sicherung. Reserviere .78/.79
für diese WLAN-MACs; .76/.77 bleiben den LAN-MACs zugeordnet. Prüfe freie
Adressen und dass dein DHCP-Server diese Reservierungen tatsächlich aktiviert hat.

Wenn SSID und Passphrase im Profil stehen, ergänzt der VTH-Plan `WLan.eth2`
und die WLAN-Netzparameter. Das erprobte Profil ist WPA2-PSK/AES; in der
Herstellertabelle heißen die Werte `Authentication=WPA/WPA2`,
`Encryption=WPA2-PSK-AES`, `DataEncryption=AES`, `KeyID=0`, `KeyType=Hex`.
Trotz dieses letzten Feldnamens wird der vorhandene Passphrase-Wert in `Keys[0]`
verwendet, wie im Referenzgerät. Andere Sicherheitsarten sind gesondert zu prüfen.

LAN bleibt Standardinterface `eth0`; die LAN-Konfiguration und MAC bleiben
erhalten. Einige Firmwarestände normalisieren bei DHCP den zweiten DNS-Wert
auf `0.0.0.0` und spiegeln NetAddrIPv4/Prioritäten. Wenn die strenge Rücklesung
des Plans daran stoppt: sichere den Nachzustand und prüfe ausschließlich diese
konkrete Normalisierung. Nicht mit pauschal deaktivierten Prüfungen fortfahren.

Erst nach erfolgreicher WLAN-Verbindung und SIP-Prüfung ziehst du ein LAN-Kabel
ab. Prüfe danach erneut beide Sprachrichtungen, Video, Ereignisse und Neustart.
Stelle die HA-Ereignisverbindung des VTH anschließend auf seine WLAN-IP um.
Die vorbereitete WLAN-Konfiguration allein ist keine Abnahme des WLAN-Betriebs.

## Zusätzliche IP-Kamera am VTH

Der Assistent kann eine optionale ONVIF-Kamera erfassen. Der Plan belegt
`VTHRemoteIPCInfo.Ipc00` mit Adresse, Anzeigename, Benutzer/Kennwort, Port 554,
`ProtocolType=Onvif`, `StreamType=Extra1`, Kanal 0. Ein bereits anders belegter
Slot stoppt den Plan. Andere Kameras oder Protokolltypen brauchen eine eigene
Schema-/Kompatibilitätsprüfung.

Aktiviere an der Kamera ONVIF und einen H.264-Substream, den das alte VTH
dekodieren kann. Eine universelle H.265-Unterstützung ist nicht zugesichert.
Öffne am VTH die Kameraübersicht, wähle den Namen und prüfe Livebild und
Favoritenbedienung. Die angepassten Kacheln ändern nicht die Fähigkeiten des
Hardwaredecoders.

Für Speicherung auf HA benötigt dieselbe Kamera zusätzlich eine gültige
RTSP-URL. Sie bleibt im privaten Profil und Backend. Der VTH-Ereignisempfänger
akzeptiert ausschließlich vorkonfigurierte Kameraadressen; das Display kann
keine beliebige URL oder einen Dateipfad an HA übergeben.
