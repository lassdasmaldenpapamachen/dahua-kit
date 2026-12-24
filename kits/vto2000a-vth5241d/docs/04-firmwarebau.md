# 04 — Firmwareaufbau und Personalisierung

## Was der ausgelieferte Builder reproduziert

`tools/firmware.py` prüft alle Eingabedateien, übernimmt die bereits entwickelte
UI-/Audio-Basis und erzeugt daraus dein neues VTH-Image, ein kombiniertes VTO-
Image sowie Original-/Custom-Partitionen für Flash und Restore. Die Quellen der
vorherigen UI-/Kernelentwicklung werden als technische Herleitung getrennt
beschrieben. Das Paket ist kein vollständig offener Ersatz für Dahuas Firmware.

Der einfache Personalisierungsbau benötigt die mitgelieferten Basisimages.
Du musst die ursprünglichen Grafikentwürfe und ARM-Analyseschritte nicht
wiederholen. Der Quellcode für die veröffentlichte Personalisierung liegt vollständig bei.

Für die vollständige native Programmdifferenz liegt zusätzlich
`source/native/sonia-patches.json` bei: 631 exakt gebundene Bytebereiche mit
zusammen 4497 geänderten Bytes gegenüber dem Hersteller-ELF. Mit
`python3 tools/rebuild_sonia.py --output build/sonia-ui-base` reproduzierst du
den gesamten entwickelten Sonia-Stand bitgenau aus der Original-SIP-Datei.
Der Profilbuilder setzt anschließend darauf die individuelle SOS-Nummer.
Die Patchliste ist eine überprüfbare Binärdifferenz, kein rekonstruierter
Hersteller-C/C++-Quellcode.

`source/native/filesystem-changes.json` nennt alle veränderten aktiven
Dateien mit Vorher-/Nachherhash. Die zugehörigen Ressourcen liegen unter
`source/native/assets`: 640 VTH-Dateien und 29 VTO-Dateien. Damit kannst du
Grafiken, Bootskript, Klingeltöne und Sprachdateien einzeln nachvollziehen.
Die Zahl der Dateien zählt auch technische Begleitdateien; sie ist keine
Behauptung über 29 verschiedene gesprochene Sätze.

## Container und Partitionsprüfung

Die äußere BIN ist ein ZIP-ähnlicher Container mit `DH` statt `PK` an den ersten
beiden Bytes. Nur im Arbeitsspeicher ersetzt der Parser diese zwei Bytes.
Er prüft ZIP-CRC und den SHA256 der gesamten Quelldatei.

Jede erlaubte Partition besitzt einen 64-Byte-U-Boot-Header. Geprüft werden
Magic `0x27051956`, Header-CRC, Payload-Länge, Payload-CRC und exakte Grenzen.

| VTH-Partition | Beginn | Ende |
|---|---|---|
| kernel | 0x02080000 | 0x02280000 |
| romfs | 0x02280000 | 0x02580000 |
| gui | 0x02580000 | 0x02880000 |
| user | 0x029e0000 | 0x033e0000 |
| data | 0x033e0000 | 0x035e0000 |

| VTO-Partition | Beginn | Ende |
|---|---|---|
| kernel | 0x02060000 | 0x02260000 |
| data | 0x02da0000 | 0x02ec0000 |

Andere Partitionen werden durch den Custom-Installer nicht angeboten.

## Kernel und bestehende Anpassungen

Die Ausgangsmodifikation änderte acht Bytes am gebundenen Einstieg von
`reliableenv_init`: ARM `mov r0, #0; bx lr`, Bytes
`00 00 a0 e3 1e ff 2f e1`. Das überspringt diesen herstellerseitigen
Integritäts-Initialisierungspfad. Es erzeugt keine gültige Herstellersignatur
und entfernt nicht pauschal sämtliche Watchdog-/Neustartfunktionen.

Für den VTH-Originalbuild liegt der geprüfte dekomprimierte Einstieg bei
Dateioffset `0x158410`, VA `0xc0160410`, Basis `0xc0008000`. Vorherige Bytes:
`0d c0 a0 e1 10 d8 2d e9`. Diese Angaben sind **keine** Suchanweisung für andere
Kernel. Der Originalkernel-Hash ist
`a902bf5323f22da843cfd31a968d4125390f97c23ea1d8e23189684d04980019`, der geänderte
dekomprimierte Hash
`88c000649c75a932abd631eeb691f7a1daf61a7985be3a45a3b6b943e017d083`.

Die VTH-Basis enthält außerdem geänderte Grafiken, Klingeltöne, den nativen
Gerätetitel aus `General.MachineName`, SOS-/Home-Anpassungen, Kamera-Kacheln,
Foto-/Video-Ereignisse und deren Rückmeldung. In der Bootkonfiguration sind
die historischen SSH-/Telnet-Dienste aktiviert. Betreibe diese Altgeräte in
einem begrenzten Geräte-/Verwaltungsnetz; keine Weiterleitung dieser Dienste
ins Internet. Es wird kein universelles Root-Kennwort behauptet.

## Sonia und die SOS-Nummer

`user-x.cramfs.img` enthält trotz Dateiname **SquashFS 3.1**, ZLIB,
Blockgröße 131072, UID 1165321 und GID 1000513. Darin liegt `bin/sonia.7za`,
gepackt mit BCJ und LZMA-Wörterbuch 24. Ein neueres Dateisystemformat wäre für
den alten Kernel nicht äquivalent.

Der gebundene Sonia-Ausgangshash ist
`035a6a88613a0b4a5af7be596b2cdf863104c5ee8be5e92a5bf80fee2e0dd141`.
Das SOS-Literal liegt bei Dateioffset `0xefe58c`, VA `0xf0658c`. Der Builder
prüft acht bereits umgelegte Pointer und drei Sprungbefehle, bevor er exakt
vier Ziffern ersetzt. Das Projekt-PIN-Literal `888888` bei VA `0xd9a47c` bleibt
unverändert. Kein globales Suchen/Ersetzen von Zahlen im ELF.

Nach dem Packen werden alle Dateieinträge, Modi, Besitzer, Zeiten, Linkziele
und alle nicht geänderten Dateiinhalte mit dem Ausgangs-Dateisystem verglichen.
Der Buildbericht nennt freien Platz, Sonia-Hash und die Hashes beider Images.
Die von 7-Zip nicht gelistete Root-Inode-Zeit wird auf den festgelegten
Buildzeitpunkt normalisiert. Das verhindert zeitabhängige Unterschiede zwischen
zwei ansonsten gleichen öffentlichen Builds.

## Namen und Kennwörter

Rufnummern, Namen, Kontakte und Zugangsdaten liegen großteils in persistenten
Gerätetabellen. Ein Ressourcenflash ersetzt diese Daten nicht automatisch.
`device.py plan` erzeugt die konkrete Provisionierung aus demselben Profil.
Damit wird der Wunsch „einmal fragen, überall einsetzen“ erfüllt, ohne einen
ungetesteten Bootprozess einzuführen, der selbstständig in Hersteller-NAND-
Konfigurationsdateien schreibt.

Wenn du nur einen Bewohnernamen änderst, reichen Rendern und ein neuer
Gerätekonfigurationsplan. Wenn du die SOS-Nummer änderst, baust und installierst
du zusätzlich den VTH-user-Inhalt neu. Das vollständige erste Custom-Setup
benötigt trotzdem alle fünf VTH-Partitionen; nur ein historisches gui/user-
Delta wäre auf einer frischen Original-SIP-Basis unvollständig.

## VTO-Ansagen

Die aktuelle VTO-DATA ersetzt die ältere Zwischenfassung. Beide VTOs erhalten
denselben deutschen Satz an kurzen, männlich gesprochenen Ansagen. Das
VTO-Kernelimage und die neueste DATA werden erst beim öffentlichen Build
zusammengefügt. Die Native-Konfiguration verwendet weiterhin die zur
Ressourcenbelegung passende Sprachwahl; ein pauschales Umschalten des
Hersteller-Sprachfelds auf einen geratenen Wert ist nicht nötig.
