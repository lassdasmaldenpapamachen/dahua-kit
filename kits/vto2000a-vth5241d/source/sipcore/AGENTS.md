# READ FIRST — angepasster SIP Core

Basis: TECH7Fox SIP Core, Quellstand 5.1.2; package.json meldet intern 5.1.1.
MIT-Lizenz liegt bei. Abhängigkeiten über package-lock.json mit npm ci installieren.
`npm run build` schreibt entsprechend webpack.config.js in den Komponentenbaum.
Das ausgelieferte Bundle enthält die Referenzanpassungen für mobile WebViews.

Ein SIP-UA-Lebenszyklus pro Browserfenster. Bestehende Session beim Zurückkehren
wieder anzeigen; bei zerstörter Verbindung sauber freigeben. Mute nicht mit
Auflegen verwechseln. Keine fremden Benutzerzugänge in das Frontend laden.

Vor Änderungen ../../docs/08-abnahme.md lesen.
Echo, Incoming, Pickup eigene Etage/Haus und fremde Etage prüfen. Fake-Mikrofon-
Browsernachweise getrennt von tatsächlichen Hörtests protokollieren.
