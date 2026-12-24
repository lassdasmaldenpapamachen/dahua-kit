# 08 — Abnahme und Nachweise

## Vier getrennte Statuswerte

`built` bedeutet: offline erzeugt und geprüft. `installed` bedeutet: die
gehashte Version wurde übertragen. `automatic_verified` bedeutet: technische
Prüfungen waren erfolgreich. `human_verified` bedeutet: ein Mensch hat das
konkrete Gerät tatsächlich gehört/gesehen/bedient. Keine dieser Aussagen
ersetzt automatisch die nächste.

In der privaten Referenz wurden die neue VTH-Oberfläche und der Android-
HA-App-Ruf mit Video, beidseitigem Ton und verstummender Innenstation bestätigt.
Die spätere Erweiterung und fünf Browserkonten wurden zusätzlich automatisch
getestet. Ein 31-Fälle-Lauf umfasste parallele Registrierungen, Echo, Incoming,
etagengebundenes Pickup, Hausruf und Gegenproben auf fremde Etagen. Er lief mit
Browser-Testmikrofonen gegen eine echte PBX. Das ist **kein** Nachweis für jedes
physische Handy oder jede neue Installationskombination.

## Vorbereitung

Prüfe Datum/NTP, fünf native SIP-Kontakte, fünf Browserregistrierungen,
beide Kameraquellen, drei VTH-Ereignisverbindungen, freien Speicher und null
unerwartet aktive Kanäle. Der Aufnahmeweg verweigert neue Aufnahmen bei weniger
als 1 GiB freiem Speicher und begrenzt parallele Aufnahmen sowie Laufzeiten.

## Native Matrix: beide Eingänge × alle Räume

Für jede Zeile einmal klingeln, am Ziel annehmen, mindestens 20–30 Sekunden
abwechselnd sprechen und normal auflegen. Keine Tür-/Toröffnung nötig.

| Eingang | Taste/Ziel | Richtige VTH/App klingelt | Video | Hinweg Ton | Rückweg Ton | Andere verstummen | Auflegen frei |
|---|---|---|---|---|---|---|---|
| 1 | R1/1001 | offen | offen | offen | offen | offen | offen |
| 1 | R2/1002 | offen | offen | offen | offen | offen | offen |
| 1 | R3/1003 | offen | offen | offen | offen | offen | offen |
| 2 | R1/1001 | offen | offen | offen | offen | offen | offen |
| 2 | R2/1002 | offen | offen | offen | offen | offen | offen |
| 2 | R3/1003 | offen | offen | offen | offen | offen | offen |

Zusätzlich beide Hausruftasten prüfen. Pro VTH einen internen Bewohneranruf,
den SOS-Knopf und Gegensprechen zu beiden Eingängen prüfen. Der anrufende
VTH darf beim eigenen Haus-/SOS-Ruf nicht erneut klingeln.

## Handytests, je tatsächlichem Benutzer und Gerät

1. HTTPS-Dashboard öffnen, Mikrofon erlauben, SIP-Registrierung abwarten.
2. Echo `*990`: eigene Stimme kommt zurück. Kein VTO-Ruf ersetzt diesen Test.
3. VTO ruft eigene Etage: Vollbild öffnet, Annehmen, Ton beidseitig, VTH verstummt.
4. Fremde Etage: kein unberechtigter Verlauf, Pickup oder Medienzugriff.
5. Hausruf: annehmen möglich, andere Teilnehmer verstummen.
6. Gegensprechen selbst starten; Stumm schaltet Mikrofon, Auflegen beendet.
7. Während Gespräch App 10 Sekunden in Hintergrund, zurück: vorhandener Ruf
   wieder sichtbar. Danach einen neuen Ruf starten.
8. Test mit durch Betriebssystem beendeter App: keine endlos blockierte PBX-
   Session; ein neuer Ruf muss nach Freigabe wieder funktionieren.
9. Gesperrtes Handy: Meldung antippen, richtige Dashboard-Route, Ruf noch gültig,
   Bild und Tasten vorhanden. Ein abgelaufener Ruf darf nicht neu angenommen werden.
10. Mobilfunk plus Tailscale: Echo und echten Ruf erneut prüfen.

Android/Chrome, Android-HA-App, iOS-Safari und iOS-HA-App sind getrennte
Testumgebungen. „Registriert“ und „RTP-Pakete vorhanden“ sind keine Hörbestätigung.

## Aufnahmen und Datenschutz

Auf jedem VTH sowie in der HA-Anrufansicht ein Foto und einen kurzen Videoclip
aufnehmen. Status-/Fehleranzeige prüfen. Die Datei muss sich öffnen lassen;
bei Video Dauer und Bildinhalt prüfen. App-Dateien tragen `mobile_<benutzer>_`
in ihrer internen Datei-ID; VTH-Dateien nicht. Der Anzeigebenutzer stammt aus
dem authentifizierten HA-Konto, nicht aus einem vom Client gelieferten Dateipfad.

Mit einem anderen Etagenkonto versuchen, dieselbe geschützte Medien-URL zu
öffnen: Zugriff muss abgewiesen werden. Ohne Anmeldung ebenso. Prüfe ferner
abgelaufene Medien und Aufnahmen nach HA-Neustart. Rohaufnahmen bleiben lokal;
für das Forum genügen geschwärzte Resultate und technische Metadaten.

Die Referenz-Aufbewahrung: manuelle Aufnahmen 14 Tage; beantwortete Türrufe
zwei Tage nach Ende; verpasste Türmedien maximal 14 Tage bzw. zwei Tage nach
Kenntnisnahme der betroffenen Etage. Der Eigentümer hat eine eigene Lesemarke;
sie verkürzt nicht heimlich die Frist anderer Bewohner.

## Neustart und Ausfall

Jeweils einzeln prüfen: VTH-Neustart, VTO-Neustart, Asterisk-Neustart,
HA-Neustart, Tailscale-Neustart und schließlich geordneter HAOS-Neustart.
Erwartet: automatische SIP-Registrierung, funktionierende Kameraquellen,
VTH-Ereignisverbindungen und gegebenenfalls genau eine NAT-Ausnahmeregel.
Plane keinen absichtlichen Stromverlust während eines Firmware-Schreibens.

Wenn nur zwei von fünf nativen Geräten online sind, zuerst den physischen
Zustand abfragen. Absichtlich ausgeschaltete Stationen sind kein Beweis für
gelöschte Konfiguration oder fehlerhafte Firmware.

## Release erst nach nachvollziehbarem Ergebnis

Speichere pro Test Zeit, Profil-/Buildhash, Geräte-ID, erwartetes Ergebnis,
beobachtetes Ergebnis und menschliche Bestätigung. Offene Zeilen bleiben offen.
Die öffentliche Beispiel-Firmware in diesem Paket ist kein automatisch
physisch abgenommener Nachbau auf deinem Gerät.
