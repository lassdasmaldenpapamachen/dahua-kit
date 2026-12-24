# dahua-kit v1.1.0-rc.1 — VTO2000A / VTH5241D reference kit

Du bekommst einen nach Modell und Hardwarestand gegliederten Gerätekatalog,
Quellen, Werkzeuge und das vollständige erste Installationshandbuch.

## Geräte und Funktionen

- VTO2000A Hardware 1.00 / dm365.
- VTH5241D Hardware 1.10 / dm365.
- Überarbeitete native VTH-Oberfläche und deutsche VTO-Ansagen.
- SIP/Asterisk, Home Assistant, Livevideo und Anrufansicht.
- Fotos und Kameraclips auf HA; optionale zusätzliche IP-Kamera am VTH.
- Privater Fernzugriff über Tailscale und HTTPS.

## Welchen Download brauchst du?

`intercom-rebuild-kit-1.0.1.zip` ist das vollständige Installationspaket.
Die gleichnamige `.zip.sha256` enthält seine Prüfsumme. Der automatische
GitHub-Quellcode-Download enthält die großen Firmwareinputs nicht.

SHA256:
`665bd0ec86e839539c2e7090473e95193e5e7e34ac0faacfa4b574865c0b5458`

Projektversion 1.1.0-rc.1 bezeichnet die neue Katalog-/Repo-Struktur. Der
Installationsdownload bleibt unverändert Paketversion 1.0.1.

## Prüfstatus und Grenzen

Öffentliche Beispielbuilds: offline geprüft, physische Abnahme noch offen.
Die Entwicklungsreferenz wurde betrieben; dies ist keine Freigabe beliebiger
Geräte, Firmwareversionen oder Mobiltelefone. Der Profilgenerator bildet
2 VTO / 3 VTH / 5 HA-Benutzer ab. Andere Anzahlen brauchen eine Anpassung.

Öffentliche Erststartkennwörter stehen im Paket und werden nach dem Ersttest
ersetzt. Das Image setzt vorhandene Gerätekennwörter nicht automatisch zurück.
Native Android-/iOS-Telefonieoberflächen und eine vollständige Aufzeichnung
beider Gesprächsrichtungen werden nicht zugesichert.

Fragen und Nachbauberichte sind in Discussions willkommen; Fehler und
Verbesserungen in Issues, Änderungen als Pull Request.

## Lizenzen

Eigene Beiträge: MIT. Die gesonderte Lizenzzuordnung liegt als `dahua-kit-LICENSE.md` bei.
Bestehende Drittanbieter-Lizenzen bleiben erhalten. Für Herstellerfirmware und
übernommene native Assets ist keine Weitergabefreigabe belegt; die Veröffentlichung
behauptet keine solche Freigabe. Das Installationsarchiv 1.0.1 bleibt unverändert.
