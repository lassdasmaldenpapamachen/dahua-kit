# Hier anfangen

## 1. Dein Gerät auswählen

Öffne den [Gerätekatalog](../devices/README.md). Prüfe Modell, Hardwarestand und
Plattform über die Geräteverwaltung. Goliath-/Avaloid-Gehäusebezeichnungen und
ähnliche Modellnummern reichen nicht. Gibt es keinen passenden Eintrag, beginne
mit einer Modellanfrage statt mit einem fremden Firmwareimage.

## 2. Die Installationskombination prüfen

Das erste Paket unterstützt VTO2000A/1.00/dm365 und VTH5241D/1.10/dm365 in der
Topologie 2 Außenstationen, 3 Innenstationen und 5 HA-Benutzer. Andere Anzahlen
sind noch keine auswählbaren Presets. Namen und Nummern sind personalisierbar.

## 3. Vollständigen Download wählen

Lies [Downloads](downloads.md) und wähle ein festes Release. Verwende dessen
vollständiges Installationspaket mit Hashdatei. Dieses Quellrepository enthält
nicht die großen Herstellerimages und Flash-Stages.

## 4. Arbeitsplatz und Sicherung vorbereiten

Für den dokumentierten Ablauf brauchst du Windows mit VDPConfig sowie Linux
mit Python, Bauwerkzeugen und Ethernet. Die Geräteversorgung muss zu deinem
konkreten Modell passen. Halte den bekannten Verwaltungszugang bereit und
sichere Geräte- und HA-Konfiguration vor Änderungen.

Die genaue Werkzeugliste und der lokale Profilassistent stehen in
[Vorbereitung](../kits/vto2000a-vth5241d/docs/02-vorbereitung.md).
Führe dortige Befehle im Hauptverzeichnis des entpackten Installationspakets aus.
Kennwörter werden lokal eingegeben, nicht in Issues oder Chats.

## 5. Mit oder ohne KI fortfahren

Arbeite die [Kapitelübersicht](index.md) in Reihenfolge ab. Ein lokaler Agent
beginnt mit [AGENTS.md](../AGENTS.md), wählt das Paket und liest dessen
AGENTS.md. Er kann vorbereiten und prüfen; physische Hör-/Displaytests bestätigst du.

Der [KI-Startprompt](agent-startprompt.txt) beschreibt den Auftrag. Erst lokale
Funktion testen, danach Tailscale/HTTPS ergänzen. Registrierung ist kein Hörtest.

## 6. Ergebnis dokumentieren

Nutze die [Abnahmematrix](../kits/vto2000a-vth5241d/docs/08-abnahme.md). Prüfe
Rufziele, Bild, beide Sprachrichtungen, Verstummen der übrigen Stationen,
Auflegen, Aufnahmen, Mobilgeräte und Neustarts. Offene Tests bleiben offen.
