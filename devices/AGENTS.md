# READ FIRST — Gerätekatalog

Lies ../AGENTS.md und ../docs/adding-models.md. Ordne nach Typ, Modell,
Hardwarestand und Plattform. Führe S2-/OEM-/Regionalvarianten nur dann zusammen,
wenn dieselbe Kompatibilität tatsächlich belegt ist.

Ein Eintrag besteht aus README.md, device.json und firmware.json. Der Katalog
verweist auf device.json. `firmware.json` führt Originalbasis und Custom-Ausgabe
getrennt mit Hash, exaktem Paketpfad, Sprache, Herkunft und Prüfstatus.

Kein Dateiname oder ähnlicher Chip beweist Kompatibilität. Ungeprüfte Einträge
bleiben `candidate`; erfolgreiche öffentliche Gerätetests brauchen konkrete
bereinigte Belege. Ein fremdes Gerät überschreibt niemals den Stand eines
vorhandenen Modells. Keine privaten Geräteseriennummern/MACs in diesem Katalog.

Große Dateien werden erst nach Herkunfts-/Rechteprüfung als Release-Assets
veröffentlicht. Keine Signatur-/Verschlüsselungsumgehung entwickeln oder
anleiten. Hersteller- und offiziell unterstützte Installationswege dokumentieren.
