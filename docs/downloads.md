# Downloads und Versionen

## Aktuell vorbereitete erste Ausgabe

**Projektrelease vorgesehen:** `v1.1.0-rc.1`.
**Enthaltene Installationsreferenz:** `intercom-rebuild-kit-1.0.1.zip`.
Dies sind unterschiedliche Versionen: neue Repo-Struktur, unveränderte Firmwarebasis.

Der öffentliche Upload ist in diesem vorbereiteten Stand noch nicht erfolgt.
Öffne nach Veröffentlichung auf der Repo-Startseite **Releases** und dort den
genannten festen Tag. Eine Vorabversion wird nicht verlässlich durch
`releases/latest` ausgewählt; verwende den festen Release-Link.

| Datei | Zweck |
|---|---|
| `intercom-rebuild-kit-1.0.1.zip` | Vollständiges erstes Installationspaket mit Werkzeugen, Handbuch und Firmwareinputs |
| `intercom-rebuild-kit-1.0.1.zip.sha256` | Äußere Integritätsprüfung dieses Downloads |
| GitHub „Source code (zip)“ | Quellstand des Repositorys; große Firmwareinputs fehlen |

SHA256 des vollständigen Pakets:

```text
665bd0ec86e839539c2e7090473e95193e5e7e34ac0faacfa4b574865c0b5458
```

Nach Herunterladen beider Dateien in denselben Ordner unter Linux:

```bash
sha256sum -c intercom-rebuild-kit-1.0.1.zip.sha256
```

Nach Entpacken wechselst du in das Hauptverzeichnis des Installationspakets und
prüfst dort `sha256sum -c SHA256SUMS`. Diese Prüfung gilt für das vollständige
unveränderte Paket, nicht für den anders gegliederten Git-Checkout.

Die Modellseiten führen Originalbasis und Custom-Beispiel separat auf.
Einzelne `.bin`-Dateien sind kein pauschaler Web-Updater-Auftrag. Richte dich
nach dem modellbezogenen Installationshandbuch.

## Vor der Veröffentlichung

Die [Weitergabefrage](../LICENSE.md) umfasst Herstellerimages und native Assets.
Solange sie offen ist, wird der vorbereitete Komplettdownload nicht als bereits
öffentlich verfügbar beworben. Der [Veröffentlichungsablauf](publishing.md)
führt diese Entscheidung ausdrücklich vor dem öffentlichen Upload auf.

## Weitere Modelle

Firmware erhält modellbezogene Dateinamen, beispielsweise:

```text
dahua-kit_VTO2000A_hw1.00_dm365_custom-1.0.2.zip
dahua-kit_VTH5241D_hw1.10_dm365_custom-1.0.2.zip
```

Diese Namen sind ein zukünftiges Schema, keine vorhandenen Downloads.
Ein solches Modellpaket enthält genaue Manifest-/Hashdateien und nur die
zugehörigen Installationsdateien. Originale bleiben zusätzlich mit ursprünglichem
Herstellerdateinamen und Hash dokumentiert. Alte veröffentlichte Dateien werden
nicht stillschweigend ersetzt. Neue Bytes bekommen eine neue Version.
