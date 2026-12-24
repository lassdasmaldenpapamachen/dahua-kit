# READ FIRST — Konfiguration, HA und PBX

Lies ../docs/05-native-konfiguration.md bis ../docs/07-fernzugriff.md.
Diese Dateien enthalten Token wie @R1_NUMBER@. Nie ungerendert installieren.
`tools/render.py` erstellt einen privaten Ausgabebaum; er deployt nichts.

HA braucht für jeden der fünf Benutzer eine eigene SIP-ID und den richtigen
Etagenkontext. Die eingehende Audio-Endpoint-Variante verwendet dasselbe AOR,
bietet aber kein SIP-Video an. Kamera-Video kommt separat über WebRTC Camera.

Bewahre 180 Ringing vor parallelem Dial, First-answer-wins/CANCEL und die
Etagenprüfung beim Pickup. Kein Berechtigungsentscheid anhand des Anzeigenamens.
Automatische Annahme bleibt aus. Öffnen des Dashboards öffnet nur die Ansicht.

`jarvis_intercom` enthält private Medienzugriffe, begrenzte Capture-Laufzeiten,
VTH-Ereignisabos und Etagenrechte. Dateien unter HA-www sind öffentlich; dort
dürfen weder SIP-/Kamerakennwörter noch HA-Tokens liegen.

Neue UI-Gestaltung ist nicht Teil dieses Pakets. Die bestehende Anrufoberfläche
wird eingebunden. Nutze Versionsparameter bei Änderungen und prüfe Cache-Wechsel.
Reale iPhone- und Android-Hintergrundtests bleiben gesonderte Abnahmepunkte.
