# READ FIRST — dahua-kit

Lies README.md, devices/catalog.json und docs/start-here.md. Dieses Repository
verwaltet mehrere mögliche Modelle; vorhandene Einträge sind keine pauschale
Freigabe für eine ganze Herstellerfamilie.

## Zuständigkeiten

- `devices/`: Modell-/Hardwareidentität, Firmwarekatalog und Nachweise.
  Lies vor Ergänzungen `devices/AGENTS.md`.
- `kits/`: konkrete Installationskombinationen. Lies zuerst die AGENTS.md des
  gewählten Pakets und dessen Unteranweisungen. Befehle mit `tools/...` und
  `private/...` sind relativ zu diesem Paket, nicht zur Repositorywurzel.
- `docs/`: übergreifender Einstieg, Navigation und Veröffentlichungsablauf.
- `tools/check-catalog.py`: ausschließlich Offline-Katalog-/Dateiprüfung.

## Invarianten

Modell, Hardwarestand, Plattform und Firmwarezweig sind getrennte Kriterien.
`offline_verified`, `reference_deployed` und physisch geprüfter öffentlicher
Build sind verschiedene Aussagen. Keine neue Modellfreigabe ohne passende
Nachweise. Bestehende Herstellerbezeichnungen in Quellbäumen erweitern den
unterstützten Gerätebereich nicht.

Übertrage nur explizit passende Herstellerupdates über deren dokumentierte
Verfahren. Entwickle oder dokumentiere keine Umgehung kryptografischer
Firmware-Schutzmechanismen.

Private Profile, Zugangsdaten, MACs, Seriennummern, Mitschnitte, Aufnahmen und
private Auditregeln bleiben außerhalb des Git-Verlaufs und der Release-Dateien.
Öffentliche Beispielkennwörter sind ausdrücklich gekennzeichnet. Ein vorhandenes
Gerätekennwort wird nicht durch einen Repo-Download zurückgesetzt.

Nutze bestehende kleine Werkzeuge. Baue keine universelle Plugin-/Flasher-
Architektur, solange nur der konkrete Paketablauf vorhanden ist. Verschiebe
keine bestehenden Tools aus ihrem Paket, ohne alle relativen Pfade und Tests
nachzuweisen. Das erste Paket bleibt eine zusammengehörige Referenz.

Große Firmwaredateien liegen in Release-Assets. Der Katalog nennt genaue
Dateinamen, Versionen, SHA256 und Herkunft. Unveröffentlichte Dateien erhalten
keinen erfundenen Downloadlink. Prüfe Veröffentlichungsrechte gesondert.

Veröffentliche keinen Release oder Forenpost ohne entsprechenden Auftrag.
Der vorliegende lokale Stand besitzt noch keine Git-Historie und keine
festgelegte öffentliche Commit-Identität.
