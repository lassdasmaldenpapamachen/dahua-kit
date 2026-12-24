# 10 — Ausführungsprotokoll für KI-Agenten

## Auftrag verstehen und einmal erfassen

Lies AGENTS.md. Erkläre dem Nutzer kurz das Zielmodell und die Schritte. Stelle
die benötigten Profilfragen zusammenhängend. Zugangsdaten werden durch
`wizard.py`/`access.py` verdeckt lokal eingegeben, nicht in den Chat.
Fehlende Angaben aus vorhandenen lokalen Inventuren zuerst lesend ermitteln.
Zeige keine privaten Sicherungen als Terminalausgabe.

Eine andere Modell-/Hardwaregeneration ist eine wesentliche Abweichung.
Erkläre die möglichen Wege: unterstütztes Modell verwenden oder eigene
Firmwareanalyse mit neuen Nachweisen. Nicht stillschweigend einen ähnlichen
Build aufspielen. Dasselbe gilt für eine andere Topologie als zwei Eingänge,
drei Räume und fünf Benutzerplätze.

## Maschinenlesbarer Zustand

Kopiere `examples/install-state.json` nach `private/install-state.json`.
Ein Eintrag enthält Stage, Geräte-ID, Status, Zeit, Ergebnistext und mindestens
einen lokalen Belegpfad. Geheimnisse gehören nicht in Ergebnistexte. Das
Protokoll ist append-only; eine spätere Korrektur ergänzt einen neuen Eintrag.

```bash
python3 tools/ledger.py private/install-state.json add --stage profile --device site --status automatic_verified --evidence private/profile.json --note 'Profil validiert; Beispiel-IDs ersetzt'
```

Der Befehl erzeugt keinen Prüfbeweis aus sich selbst. Der Agent muss die
angegebene Handlung tatsächlich durchgeführt haben. Bei `human_verified`
ist zusätzlich `--human-answer` mit der knappen tatsächlichen Nutzerantwort
erforderlich. Leere/erfundene Belegpfade werden nicht akzeptiert.

## Phasen und Übergänge

| Phase | Voraussetzung | Fortschrittsbeleg | Nächster Schritt |
|---|---|---|---|
| profile | Hardwarebereich geklärt | validiertes privates Profil | Bestand sichern |
| backup | funktionierender bekannter Zugang | All + Kontakte + Identität | Original-SIP |
| stock | passendes signiertes Original | authentifizierte Version | Custom offline bauen |
| build | gehashte Inputs | Buildbericht, alle CRC/Größen | RAM-Probe |
| probe | ein gebundenes Ziel | RAM_CHECK_OK + Abbruchbeleg | Flash scharfstellen |
| flash | frischer Probe-Nachweis | alle Transfers + success | Anwendung/Display prüfen |
| provision | frische SIP-Sicherung | Plan + Rücklesejournal | PBX/HA |
| ha | gültige Konfiguration | Registrierung, Kamera, Benutzerrechte | Fernzugriff |
| remote | TLS/DNS/Tailnet passend | Echo und Medienpfad | echte Matrix |
| acceptance | tatsächliche Geräte bereit | Nutzerantworten pro Matrixzeile | Abschluss |

## Exakte physische Prompts

**Vor RAM-Test:** „Der RAM-Test für [Gerät, LAN-IP, Port] meldet READY und wartet
bis [Uhrzeit]. Bitte nur dieses Gerät etwa fünf Sekunden von seiner bestätigten
Stromversorgung trennen und wieder einschalten. LAN bleibt dran. Ist es wieder an?“

**Vor Flash:** „Der geprüfte Schreiblauf für [Gerät] meldet READY. Bitte dieses
Gerät einmal fünf Sekunden aus- und einschalten. Danach eingeschaltet lassen,
bis ich alle Schreibschritte und den Neustart bestätigt habe.“

**Bei Trafo:** „Der PoE-Port schaltet die externe Versorgung nicht aus. Bitte
die externe Stromzufuhr dieses VTH trennen; die anderen Geräte bleiben an.“

**Erster Audiotest:** „Öffne das Dashboard entsperrt in [Browser/HA-App]. Im Tab
Audiotest auf Echo testen tippen und etwa 20 Sekunden sprechen. Kommt deine
eigene Stimme zurück? Danach dieselbe Karte zum Auflegen antippen.“

**Echter Ruf:** „Bitte an [Eingang] die Taste für [Raum] drücken. Am [Handy/VTH]
annehmen, 20–30 Sekunden in beide Richtungen sprechen. Verstummen die anderen
Stationen? Sind Bild und beide Sprachrichtungen vorhanden?“

**Hintergrundtest:** „Lass das Gespräch laufen, wechsle zehn Sekunden in eine
andere App und zurück. Wird es wieder angezeigt? Kannst du danach auflegen
und sofort einen neuen Ruf beginnen?“

Frage rechtzeitig vor einem Test, ob jemand am Gerät ist. Ein Ablaufdatum des
Testfensters ist keine Zustimmung und keine Bestätigung eines Stromzyklus.
Keine langen unbeobachteten Sleeps; spätestens nach etwa einer Minute einen
kurzen sinnvollen Fortschrittsbericht geben.

## Abschlussbericht

Nenne verwendete Versionen und Buildhash, tatsächlich migrierte Geräte,
automatische Ergebnisse, menschlich bestätigte Wege und noch offene Tests.
Keine Aussage „100 % production ready“, wenn die physische Matrix oder iOS-
Abnahme fehlt. Bewahre Vorher-/Nachher-Dokumentation und Rollbackpfad auf.
Ein Forenpost ist erst ein Entwurf, bis der Nutzer die Veröffentlichung beauftragt.
