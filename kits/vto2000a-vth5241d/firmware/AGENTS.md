# READ FIRST — Firmware

Lies ../docs/03-flash.md und ../docs/04-firmwarebau.md.
Die Eingangsdateien sind anhand inputs/manifest.json gebunden. `inputs` enthält
Originalpakete und die bereits entwickelte UI-/Audio-Basis. `example` enthält
den neuen öffentlichen Beispielbuild mit SOS 1098. Nur dessen erlaubte
Partitionen sind für den Custom-Installer vorgesehen.

VTH: kernel, romfs, gui, user, data. VTO: kernel und aktuelle deutsche data.
Regionen stehen ausführbar in ../tools/{partition_checks,vto_partition_checks}.py.
Fehlende/zusätzliche Partitionen oder ungültige CRC/SHA: Abbruch vor Netzwerkaktion.

Der VTH-user-Container heißt cramfs.img, enthält aber SquashFS 3.1 mit ZLIB und
131072-Byte-Blöcken. Sonia liegt darin in einem BCJ/LZMA:24-7z-Archiv.
Keine aktuelle SquashFS-4-Datei unterschieben. Metadaten und alle nicht
geänderten Dateiinhalte müssen erhalten bleiben.

Der Builder patcht vier Ziffern am gebundenen SOS-Literal und prüft acht
Pointer, drei Sprungbefehle und die unberührte Projekt-PIN. Er kopiert keine
Gerätekennwörter ins Firmwareimage. Kontakte und Titel provisioniert device.py.

Herstellersignaturen werden durch CRC-Reparaturen nicht gültig. Custom-BIN
nicht als regulär signiertes VDPConfig-Upgrade anbieten. RAM-Test, gezielter
TFTP-Flash und Originalpartitionen für Restore sind obligatorisch.
