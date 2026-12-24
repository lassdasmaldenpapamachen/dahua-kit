# READ FIRST — Intercom rebuild kit

Lies zuerst README.md, docs/01-architektur.md und docs/10-agentenprotokoll.md.
Dies ist eine reale Firmware-/Telefonieinstallation. Offline-Build, installierter
Stand, automatische Prüfung und menschlicher Hörtest sind getrennte Zustände.

## Auftrag und Grenzen

Du führst den Nutzer durch genau diese Referenz: VTO2000A/1.00/dm365 und
VTH5241D/1.10/dm365, zwei Eingänge, drei Innenstationen, fünf HA-Konten.
Bei anderer Hardware nicht anhand ähnlicher Modellnamen weiterflashen.
Verwende ein einziges privates Profil. Frage Namen, Zahlen und Netzwerte nicht
wiederholt ab. Änderungen am Profil erfordern erneutes Rendern und eine
Konsistenzprüfung; eine neue SOS-Nummer erfordert einen neuen VTH-Build.

## Reihenfolge

1. Hashes prüfen, docs/02-vorbereitung.md abarbeiten, Profil speichern.
2. Bestehende Geräte per passender Login-Generation lesen und sichern.
3. Modell, Hardware, Prozessor, LAN-MAC und Seriennummern-Hash binden.
4. Original-SIP einzeln installieren; neue Anmeldung und Version nachweisen.
5. Custom-Build und Restore-Partitionen offline validieren.
6. RAM-Test vor jedem Flash; nur nach passendem Nachweis Flash scharfstellen.
7. Konfigurationsplan aus frischer Sicherung erstellen, prüfen, anwenden,
   jede Tabelle und Kontaktänderung zurücklesen.
8. PBX, HA, Video, Benutzerzuordnungen und erst dann Fernzugriff aktivieren.
9. Matrix in docs/08-abnahme.md vollständig ausfüllen.

Der vorhandene Auftrag kann Geräteänderungen erlauben. Frage dann nicht vor
jedem reversiblen Schritt erneut. Physische Aktionen erfolgen jedoch erst,
wenn der passende Installer READY meldet. Bei Clear Config muss der Nutzer den
konkreten Verlust alter Projekteinstellungen kennen und akzeptiert haben.

## Harte Invarianten

- Nie ein komplettes BIN an `flwrite` geben. Nur die geprüften Einzelpartitionen.
- Nie Bootloader, PD, MCU, Geräteseriennummern oder fremde Ports verändern.
- Nur ein Zielgerät kalt starten. LAN-MAC und WLAN-MAC sind nicht austauschbar.
- PoE-Reset schaltet ein extern versorgtes VTH nicht aus.
- Während eines Schreibvorgangs Strom anlassen, auch nach einem UI-Timeout.
- SIP-Kennwort höchstens 14 ASCII-Zeichen im unterstützten Generator.
- Keine Kennwörter in Chat, Prozessargumente, öffentliches www oder Beleglogs.
- Keine private Sicherung, Aufnahme oder Paketaufzeichnung ins Release-ZIP.
- Browser erhält nur den SIP-Zugang seines authentifizierten HA-Benutzers.
- Pickup nur eigene Etage oder Hausruf; CallerID ist keine Autorisierung.
- Cloudflare-DNS transportiert kein RTP. Kein öffentliches Portforwarding für SIP.
- Bei Abweichung vom erwarteten Hash/Modell/Schema stoppen und Ursache nennen.

## Navigation und Arbeitsteilung der Dateien

- `tools/`: kleine Python-Werkzeuge; Standardbibliothek, kein Installer-Framework.
- `firmware/AGENTS.md`: Binärformate, Grenzen und Wiederherstellung.
- `templates/AGENTS.md`: HA/PBX-Kontrakte und getrennte Benutzerrechte.
- `source/sipcore/AGENTS.md`: Browser-Lebenszyklus und reproduzierbarer Bundle-Bau.
- `docs/10-agentenprotokoll.md`: genaue Fragen, Haltepunkte, maschinenlesbarer Zustand.

Prüfe zuerst offline. Schreibe Fortschritt mit `tools/ledger.py` in
`private/install-state.json`. Setze keinen Hörtest auf bestanden, wenn nur RTP
gezählt wurde. Nenne fehlende physische Prüfungen ausdrücklich. Veröffentliche
keinen Forenbeitrag ohne einen gesonderten Veröffentlichungsauftrag.
