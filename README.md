# dahua-kit

**Firmware, Werkzeuge und nachvollziehbare Anleitungen für Dahua-Gegensprechanlagen.**

Du findest hier Geräte nach **VTO/VTH → Modell → Hardwarestand → Firmware**.
Jede Kombination hat ihren eigenen Prüfstatus. Gemeinsam erprobte Geräte,
Home Assistant und Fernzugriff sind als Installationspakete beschrieben.

**[Hier anfangen](docs/start-here.md)** · **[Geräte auswählen](devices/README.md)** ·
**[Downloads](docs/downloads.md)** · **[Handbuch](docs/index.md)** ·
**[Mitmachen](CONTRIBUTING.md)**

## Der erste dokumentierte Aufbau

| Gerät | Hardware / Plattform | Stand |
|---|---|---|
| [VTO2000A](devices/vto/VTO2000A/hw-1.00-dm365/README.md) | 1.00 / dm365 | Entwicklungsreferenz betrieben; öffentliche Beispielbuilds offline geprüft |
| [VTH5241D](devices/vth/VTH5241D/hw-1.10-dm365/README.md) | 1.10 / dm365 | Entwicklungsreferenz betrieben; öffentliche Beispielbuilds offline geprüft |

Das [erste Installationspaket](kits/vto2000a-vth5241d/README.md) verbindet eine
überarbeitete native VTH-Oberfläche und deutsche VTO-Ansagen mit SIP/Asterisk,
Livevideo und einer Home-Assistant-Anrufansicht. Du kannst Fotos und Kameraclips
vom Handy oder VTH auf HA speichern, interne Kontakte und Haus-/SOS-Rufe nutzen
und eine zusätzliche IP-Kamera am VTH anzeigen. Für unterwegs ist Tailscale
mit HTTPS dokumentiert.

Der Generator dieses Pakets bildet derzeit **2 VTO, 3 VTH und 5 HA-Benutzer**
ab. Eine andere Anlagengröße braucht eine Anpassung. Die physische Abnahme der
öffentlichen Beispielbuilds steht noch aus. Andere Modelle sind nicht allein
durch den Projektnamen oder einen Hersteller-Aufkleber freigegeben.

Die HA-Ansicht ist kein nativer Android-/iOS-Telefonieersatz. Kameraclips sind
keine zugesicherte Aufzeichnung beider Gesprächsrichtungen. Der SOS-Knopf ruft
interne Gegenstellen, keine Notrufleitstelle.

## So findest du das Richtige

1. Wähle im [Gerätekatalog](devices/README.md) das tatsächlich ausgelesene Modell
   und den Hardwarestand.
2. Lies den Prüfstatus und die passende Installationskombination.
3. Lade den vollständigen Installationsdownload eines festen Releases.
4. Folge der mitgelieferten Anleitung: sichern, prüfen, installieren und testen.

Dieser Git-Checkout enthält Quellen und Anleitungen. Große Herstellerimages
und vorbereitete Flash-Partitionen werden als separate Release-Dateien geführt.
Der automatische GitHub-Download **„Source code (zip)“ ist kein vollständiger
Installationsdownload**. Siehe [Downloads](docs/downloads.md).

## Mit einem KI-Assistenten

Beginne mit [AGENTS.md](AGENTS.md). Ein lokaler Agent mit Terminalzugriff liest
zuerst das richtige Modell und Paket. Er nutzt dessen dokumentierten Ablauf
und fragt gezielt nach physischen Aktionen und Hörtests. Ein gewöhnlicher Chat
ohne lokalen Zugriff kann dich nur anleiten.

## Weitere Geräte und Mitarbeit

Neue VTO-/VTH-Modelle bekommen eigene Verzeichnisse und Nachweise. Ein hochgeladenes
Firmwarepaket ist noch kein Kompatibilitätsnachweis. [So ergänzt du ein Modell](docs/adding-models.md).

Nutze Discussions für Hilfe und Nachbauten, Issues für konkrete Fehler oder
Verbesserungen und Pull Requests für Änderungen. Auch verständlichere Anleitungen,
Übersetzungen und echte Funktionstests helfen. Beachte [CONTRIBUTING.md](CONTRIBUTING.md)
und die [Lizenz- und Herkunftshinweise](LICENSE.md).

Hilf mit, weitere Geräte nachvollziehbar zu dokumentieren und den nächsten Nachbau einfacher zu machen.
