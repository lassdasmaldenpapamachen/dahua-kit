# Bei dahua-kit mitmachen

Du kannst mit Code, Dokumentation, Übersetzungen, Fehlerberichten und echten
Gerätetests helfen. Wähle den kleinsten nachvollziehbaren Beitrag.

## Fragen und Nachbauten

Nutze Discussions für Einrichtungsfragen und Erfahrungsberichte. Nenne Paket-
und Firmwareversion, Modell/Hardwarestand, Arbeitsschritt und beobachtetes
Ergebnis. Entferne persönliche Daten vor dem Hochladen. Ein SIP-Status oder
ein erfolgreicher Build ersetzt keine bestätigte Audio-/Videofunktion.

## Änderungen

1. Erstelle einen Fork und einen Branch für deine Änderung.
2. Lies AGENTS.md sowie die Anweisungen im betroffenen Paket.
3. Beschränke den Pull Request auf ein Problem oder eine zusammengehörige Änderung.
4. Aktualisiere die betroffenen Anleitungen und führe passende Offline-Tests aus.
5. Nenne praktische Tests getrennt und lasse nicht ausgeführte Tests offen.

Prüfe den Katalog aus der Repositorywurzel mit:

```bash
python3 tools/check-catalog.py
```

Der Befehl überprüft Katalogreferenzen und die Trennung von Quellen und großen
Firmwaredateien. Er prüft keine Firmwarefunktion und kontaktiert kein Gerät.

Neue Hardware erhält einen eigenen [Modelleintrag](docs/adding-models.md).
Sende große Firmwaredateien nicht als Git-Commit. Ein Review der Herkunft,
Rechte und Nachweise geht ihrer Aufnahme als Release-Datei voraus.

Für reinen Dokumentationstext sind keine erfundenen Gerätetests erforderlich.
Für Audio-/Rufplan-/Firmwareänderungen beschreibst du die betroffenen Geräte,
Funktionen und tatsächlich vorhandenen Nachweise.

Kennwörter, private Domains, reale Benutzerprofile, MACs, Seriennummern,
Hausaufnahmen und Netzwerkmitschnitte gehören nicht in öffentliche Beiträge.
