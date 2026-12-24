# 03 — Flashen, Schritt für Schritt

## A. Originale SIP-Basis installieren

Du brauchst die bereits gesicherte Geräteidentität und das zur alten Firmware
passende Netzwerkkennwort. In der Referenz wurde **VDPConfig 1.8.4.0** auf Windows
verwendet. Das Windows-Programm ist nicht in diesem ZIP enthalten. Beziehe es
über den Hersteller-/Händler-Support; prüfe die tatsächlich installierte
Version. Andere Versionen können andere Menüs anbieten.

1. Nur ein Ziel auswählen. LAN-IP, Modell und MAC mit deiner Inventur vergleichen.
   Nach einer neuen Suche kann sich die Zeilenreihenfolge ändern.
2. Unter Search setting den bekannten Netzwerkzugang setzen. Ein WLAN-Duplikat
   desselben VTH ist kein zweites Gerät.
3. In der **Einzelzeile** Browse wählen. Für VTH `firmware/inputs/vth-vendor.bin`,
   für VTO `firmware/inputs/vto-vendor.bin` wählen. Die originalen Dateinamen und
   SHA256 stehen in `firmware/inputs/manifest.json`.
4. Upgrade Type **Main Program**. Der erprobte Generationswechsel nutzte
   **Clear Config**. Das löscht Projekteinstellungen. Erst fortfahren, wenn
   die Sicherung vorliegt und du diesen konkreten Verlust akzeptiert hast.
5. Upgrade bestätigen. LAN und Strom angeschlossen lassen. Kein Batch-Upgrade.
6. Abschluss und normalen Neustart abwarten. Die Netzwerkadresse kann sich ändern;
   erneut suchen und an derselben MAC/Seriennummer zuordnen.
7. Mit dem jetzt gültigen Zugang authentifiziert Version und Identität lesen.
   Initialisiere/ändere das Geräte-Administratorkennwort gegebenenfalls über die
   reguläre Verwaltung. Das Paket errät keine Firmwarephasen-Kennwörter.
8. Die erwarteten Versionen aus Kapitel 01 müssen exakt passen. Neue Sicherung
   mit `device.py backup` ohne Legacy-Option erstellen.

Ein Fortschrittsbalken oder grünes Symbol reicht nicht als Versionsnachweis.
Ein Loginfehler nach dem Wechsel beweist nicht automatisch einen Fehlflash.

**Die Custom-BINs nicht erneut auf diesem Weg versuchen.** Der normale Updater
hat modifizierte Pakete mit `Invalid`/0 % abgewiesen. Die folgende Installation
benutzt die geprüften Einzelpartitionen im unveränderten Bootloader.

## B. Recovery-Host vorbereiten

Ein Linux-Rechner hängt im selben Ethernet-Segment wie das Ziel. Das Profil
nennt sein Interface, beispielsweise `enp1s0`. Es laufen keine anderen TFTP-
Server. Die Adressen 192.168.1.1, 192.168.254.254 und 192.168.1.108 dürfen dort
nicht belegt sein. Das Werkzeug prüft Konflikte vor Änderungen.

Prüfe am exklusiv belegten Switchport eine schnelle Freigabe nach Link-Up.
Im Referenzfall verhinderten die bisherigen STP-Einstellungen das kurze
Bootloaderfenster. `edgeport` und deaktivierter STP-Portmodus ermöglichten den
Test. Der isolierte Beitrag jeder Einstellung ist nicht bewiesen. Sichere die
vorherige Portkonfiguration, ändere nur diesen Geräteport und stelle sie danach
wieder her. Kopiere keine portnummernspezifischen Befehle aus fremden Anlagen.

Der Installer setzt temporäre /32-Adressen, eine Zielroute und einen permanenten
ARP-Nachbarn auf genau die bekannte **LAN-MAC**. Er kündigt nur seine temporäre
Gateway-Adresse gerichtet an dieses Gerät an. Er bietet eine einmalige
Steuerdatei und ausschließlich die erlaubten Partitionsdateien an.

## C. Rein lesender RAM-/Abbruchtest

Zuerst offline:

```bash
python3 tools/recovery.py private/profile.json r2 probe --stage build/firmware/vth --dry-run
```

Danach ohne laufende Gespräche scharfstellen:

```bash
sudo python3 tools/recovery.py private/profile.json r2 probe --stage build/firmware/vth --state private/recovery --seconds 240 --armed
```

Warte auf `READY r2 MODE probe`. **Erst jetzt** genau dieses VTH fünf Sekunden
stromlos machen und einschalten. Bei passendem PoE den bestätigten Port
aus-/einschalten. Bei Trafo die externe Versorgung trennen, LAN bleibt dran.

Der RAM-Test führt aus:

```text
tftp 81a00000 custom-kernel-x.cramfs.img
iminfo 81a00000
tftp 81a00000 .RAM_CHECK_OK
tftp 81a00000 .INTENTIONAL_MISSING
tftp 81a00000 .MUST_NOT_RUN
```

Es gibt **kein `flwrite`**. Erfolg bedeutet Kernel übertragen,
`.RAM_CHECK_OK` und `failed.txt` übertragen, `.MUST_NOT_RUN` nicht erreicht.
Die absichtlich fehlende Datei prüft den Abbruchpfad. Erwarteter Abschluss:
`TARGET RAM PROBE PASSED r2`. Der Nachweis bindet MAC, Serienhash und Stage-
Manifest. Er gilt maximal 24 Stunden. Ein neuer Build verlangt einen neuen Test.

Wenn keine TFTP-Anfrage kommt: Zielstrom, Anschluss, LAN-MAC, Interface,
VLAN und Link-/STP-Verzögerung prüfen. Kein Flash auf Verdacht. Die Laufzeit
endet begrenzt; temporäre Netzwerkänderungen werden zurückgenommen.

## D. Custom schreiben

Nach erfolgreichem RAM-Test und normalem Geräteboot:

```bash
sudo python3 tools/recovery.py private/profile.json r2 flash --stage build/firmware/vth --state private/recovery --seconds 600 --armed
```

Warte auf `READY ... MODE flash`, dann denselben gezielten Kaltstart ausführen.
Ab diesem Einschalten bleibt die Versorgung an. Der Installer überträgt für
VTH der Reihe nach kernel, romfs, gui, user und data; für VTO nur kernel und data.
`tftp` und `flwrite` stehen bewusst in getrennten Steuerzeilen.

Für Eingang 1 lautet derselbe Befehl mit `sw` und `--stage build/firmware/vto`.
Zuerst auch dort einen eigenen `probe` ausführen. Nie das gesamte BIN als
Partitionsdatei verwenden.

Erforderliche Belege: alle vorgesehenen Transfers, `.ALL_WRITES_RETURNED_OK`
und `success.txt`; kein `failed.txt`. Bei unvollständigem Lauf Strom anlassen,
Log prüfen und nicht blind erneut starten. Ein verspäteter Einschaltzeitpunkt
bekommt nach Ausgabe der Steuerdatei das volle begrenzte Schreibfenster.

## E. Nachkontrolle

1. Gerät normal booten lassen. Anmeldung und Identität erneut prüfen.
2. VTH: sichtbare neue Oberfläche bestätigen lassen. Die Versionszeichenfolge
   bleibt herstellerseitig gleich; sie beweist die UI-Modifikation nicht.
3. VTO: deutsche Ansage praktisch hören; Audioeinstellungen erst nach Kapitel 05.
4. Transfernachweise, Build-Hash und frische Sicherung im Installationsprotokoll ablegen.
5. Temporäre Adressen/Route/ARP-Eintrag und Listener dürfen nicht mehr bestehen.
6. Switchport exakt auf den vorher gesicherten Stand zurücksetzen.
7. Erst danach das nächste Gerät beginnen.

Ein Kernel-/Partitions-Restore ist in [Kapitel 09](09-wiederherstellung.md)
beschrieben. Er ersetzt kein vollständiges NAND-Backup und keinen beliebigen
Downgrade auf eine ältere Firmwaregeneration.
