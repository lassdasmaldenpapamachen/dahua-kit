# dahua-kit veröffentlichen — Schritt für Schritt

Stand: 22. Dezember 2026. Diese Anleitung beschreibt die erste Veröffentlichung
des vorbereiteten Ordners. Es wurde noch kein GitHub-Repository angelegt,
kein Commit erstellt und nichts hochgeladen.

## 1. Dateien herunterladen und entpacken

Du erhältst zwei getrennte Bestandteile:

| Bestandteil | Wohin er gehört |
|---|---|
| `dahua-kit-repository-20261222.zip` | Entpacken; Inhalt des Ordners `dahua-kit` kommt ins Git-Repository |
| `intercom-rebuild-kit-1.0.1.zip` und `.zip.sha256` | Unverändert aufbewahren; später als Release-Dateien hochladen |

Der vollständige Firmwaredownload wird nicht in den Quellordner kopiert.
Der übergeordnete Arbeitsordner, private Backups und alte Projektdateien werden
nicht veröffentlicht. GitHub-Uploads im Browser sind auf 100 Dateien gleichzeitig
begrenzt; für diesen Quellbaum ist GitHub Desktop der einfachere Weg.
[GitHub: Dateiupload](https://docs.github.com/en/repositories/working-with-files/managing-files/adding-a-file-to-a-repository).

## 2. Öffentliche Identität festlegen

Melde dich bei GitHub mit dem Konto an, unter dem `dahua-kit` erscheinen soll.
Du kannst dein Konto oder eine Organisation verwenden. Konto-/Organisationsname
wird Teil der öffentlichen Adresse. Wenn das Projekt keine Verbindung zu deinem
privaten Namen zeigen soll, berücksichtige auch Profil, Avatar und alte öffentliche
Beiträge dieses Kontos.

Öffne **Profilbild → Settings → Emails** und aktiviere **Keep my email addresses
private**. Kopiere die dort genannte GitHub-`noreply`-Adresse. Stelle in GitHub
Desktop unter den Git-/Autor-Einstellungen deinen gewünschten öffentlichen
Autornamen und diese Adresse ein, bevor du den ersten Commit erzeugst.
Bei mehreren Konten die zum gewählten Konto gehörende Identität verwenden.

Die genaue `noreply`-Adresse kommt aus deinem Konto; erfinde sie nicht. Die
Einstellung verbirgt deine persönliche E-Mail, nicht das gesamte GitHub-Profil.
[GitHub: Commit-E-Mail](https://docs.github.com/en/account-and-profile/how-tos/email-preferences/setting-your-commit-email-address).

## 3. Lokales Repository mit GitHub Desktop anlegen

Installiere GitHub Desktop von der offiziellen Downloadseite und melde dich
dort an. Unter Windows/macOS:

1. **File → New repository** öffnen.
2. Name: **`dahua-kit`**.
3. Beschreibung: **Firmware, tools and guides for Dahua VTO/VTH intercoms, Home Assistant and Tailscale.**
4. Als Local Path einen neuen, sauberen Elternordner wählen. Desktop legt darin
   den Projektordner `dahua-kit` an. Nicht den privaten Entwicklungsordner auswählen.
5. Keine zusätzliche README, Lizenz oder `.gitignore` erzeugen lassen.
6. **Create repository** wählen.
7. Den Inhalt des vorbereiteten `dahua-kit`-Ordners in diesen neuen Projektordner
   kopieren, einschließlich `.github`, `.gitignore` und `.gitattributes`.
   Den erzeugten `.git`-Ordner behalten. Keine zweite Ebene `dahua-kit/dahua-kit` anlegen.

Erwartetes Ergebnis: Direkt im lokalen Projektordner liegen README.md,
AGENTS.md, devices/, kits/, docs/ und tools/. Das ist zunächst nur lokal.

GitHub Desktop hat keine offizielle Linux-Ausgabe. Wenn du auf Linux arbeitest,
nutze stattdessen den Terminalweg in Abschnitt 13.
[GitHub Desktop](https://desktop.github.com/) ·
[Erstes Repository](https://docs.github.com/en/desktop/overview/creating-your-first-repository-using-github-desktop).

## 4. Inhalt vor dem ersten Upload prüfen

Öffne README.md. Kontrolliere, dass die beiden Modellseiten und das Handbuch
erreichbar sind. Mit Python 3 im Projektordner:

```bash
python3 tools/check-catalog.py
```

Unter Windows kann der Python-Aufruf `py -3 tools/check-catalog.py` heißen.
Erwartet: zwei gültige Geräteeinträge und die Meldung, dass kein Gerätetest
durchgeführt wurde. Dieser Test prüft Katalog und Struktur, keine Firmwarefunktion.

Prüfe in Desktop unter **Changes** die zu übernehmenden Dateien. Es dürfen keine
privaten Profile, Gerätebackups, Aufnahmen, `.env`, Mitschnitte oder vollständigen
Firmwareimages enthalten sein. Native Demonstrations-/UI-Assets sind Bestandteil
des vorbereiteten Quellbaums und haben eigene Herkunftshinweise.

Einmalige offene Veröffentlichungsentscheidungen stehen in **LICENSE.md**:
Lizenz für die eigenen Teile festlegen und Weitergabe der Hersteller-/Drittteile
klären. Die vorhandenen MIT-/GPL-Hinweise nicht entfernen. Gib nicht pauschal dem
ganzen Repo eine MIT-Lizenz, wenn sie nicht für alle enthaltenen Teile gilt.
Auch ein privater GitHub-Upload ist eine Übertragung an einen externen Dienst;
beachte dies bei Dateien, deren Weitergabe noch offen ist.

## 5. Ersten Commit erstellen und privat hochladen

1. In Desktop bei Summary eintragen:
   **Initial dahua-kit catalogue and VTO2000A/VTH5241D reference kit**.
2. Gewünschte öffentliche Autoridentität noch einmal prüfen.
3. **Commit to main** wählen.
4. **Publish repository** anklicken.
5. Account bzw. Organisation prüfen, Name **dahua-kit**.
6. **Keep this code private** zunächst aktiviert lassen.
7. **Publish Repository** wählen.

Du musst vorher nicht zusätzlich ein gleichnamiges leeres Repo auf der Website
anlegen; Desktop erledigt das. Ein bereits vorhandenes Repo muss stattdessen
geklont und befüllt werden, damit kein zweites Projekt entsteht.
[GitHub: Mit Desktop veröffentlichen](https://docs.github.com/en/desktop/adding-and-cloning-repositories/adding-an-existing-project-to-github-using-github-desktop).

## 6. Privaten Stand im Browser kontrollieren

In Desktop **Repository → View on GitHub** öffnen. Prüfe:

- Repo heißt `dahua-kit`; die README ist direkt sichtbar.
- Gerätekatalog → Modell → Hardwarestand → Firmwareeintrag ist navigierbar.
- Die zwölf Kapitel unter dem ersten Paket sind erreichbar.
- Commit-Autor und E-Mail entsprechen deiner öffentlichen Identität.
- Modell-/Prüfstatus, Paketversion und Lizenzhinweise sind korrekt.

Eine versehentlich eingecheckte persönliche Information ist nicht durch einen
zweiten löschenden Commit aus der Historie entfernt. Veröffentliche einen
betroffenen Verlauf nicht; bereinige ihn zuerst. Die vorbereitete Quelle enthält
keine alte Git-Historie.

## 7. Repository öffentlich schalten

Erst wenn der Inhalt einschließlich Weitergabestatus feststeht:

1. Im Repository **Settings → General** öffnen.
2. Unter **Danger Zone → Change repository visibility** auf **Public** ändern.
3. GitHubs Bestätigungsschritte ausführen.
4. Die Repo-Adresse in einem privaten Browserfenster ohne Anmeldung öffnen.

Erwartete Adresse: `https://github.com/DEIN-ACCOUNT/dahua-kit`.
`DEIN-ACCOUNT` ist ein Platzhalter; nimm die tatsächliche URL aus dem Browser.

Noch unklare Herstellerdateien/Assets werden vor diesem Schritt nicht einfach
mitveröffentlicht. Ein Quellen-/Dokumentationsstart ohne Komplettfirmware muss
auch in README, Downloads und Forenpost entsprechend bezeichnet werden.

## 8. Mitarbeit und Wiki einschalten

Unter **Settings → General → Features**:

1. **Issues** einschalten. Die drei Vorlagen im Repo werden automatisch angeboten.
2. **Discussions** einschalten. Kategorien für „Fragen“, „Nachbauten“ und „Ideen“ anlegen.
3. **Wikis** einschalten, wenn du den zusätzlichen Wiki-Einstieg möchtest.
4. Im Tab **Wiki → Create the first page** die Seite **Home** erstellen.
5. Text aus `docs/wiki-home.md` übernehmen. `[[REPO_URL]]` durch die echte Repo-URL
   ersetzen. Speichern.

Die Wiki-Seite verlinkt auf das versionskontrollierte Handbuch. Neue
Installationsanleitungen werden im Repo gepflegt, nicht zusätzlich im Wiki.
Unter den Security-Einstellungen kannst du **Private vulnerability reporting**
aktivieren, damit der in SECURITY.md beschriebene Meldeweg verfügbar ist.

Optional unter About die Beschreibung und Themen wie `dahua`, `intercom`,
`home-assistant`, `sip`, `vto`, `vth` und `tailscale` eintragen.
[GitHub: Discussions](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/enabling-or-disabling-github-discussions-for-a-repository).

## 9. Ersten Release vorbereiten

1. Auf der Repo-Startseite **Releases → Draft a new release**.
2. Neuer Tag: **`v1.1.0-rc.1`**; Target: der geprüfte Stand von `main`.
3. Titel: **dahua-kit v1.1.0-rc.1 — VTO2000A / VTH5241D reference kit**.
4. Beschreibung aus `docs/release-notes.md` übernehmen und gegen den tatsächlichen
   Upload prüfen.
5. Nach geklärter Weitergabe diese beiden Dateien in das Release-Dateifeld ziehen:
   `intercom-rebuild-kit-1.0.1.zip` und `intercom-rebuild-kit-1.0.1.zip.sha256`.
6. **This is a pre-release** aktivieren. Noch nicht als stabile Empfehlung markieren.
7. Zunächst **Save draft**. Dateinamen, Größen und Beschreibung kontrollieren.
8. Erst dann **Publish release**.

Die Versionsnummer 1.1.0-rc.1 bezeichnet die neue Projektzusammenstellung; das
vollständige Installationspaket bleibt die unveränderte Referenz 1.0.1.
Ein Hochladen oder Neuverpacken ersetzt keinen physischen Funktionstest.
[GitHub: Release erstellen](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository).

## 10. Download von außen prüfen und verlinken

1. Release in einem privaten Browserfenster öffnen.
2. Beide Dateien frisch herunterladen und SHA256 prüfen.
3. Archiv entpacken und im entpackten Hauptverzeichnis `sha256sum -c SHA256SUMS` prüfen.
4. Bestätigen, dass README, Handbuch, Werkzeuge und Firmwareinputs vorhanden sind.
5. In `docs/downloads.md` den vorbereiteten Stand durch den tatsächlichen festen
   Release-Link ersetzen. Den Prüfstatus der Firmware unverändert korrekt lassen.
6. In den beiden `firmware.json`-Dateien die tatsächliche Release-URL und
   Download-URL ergänzen; Weitergabestatus nur entsprechend geklärtem Ergebnis ändern.
7. Änderungen committen und **Push origin** wählen. Katalogprüfung wiederholen.

Für die erste Vorabversion ist der feste Link
`https://github.com/DEIN-ACCOUNT/dahua-kit/releases/tag/v1.1.0-rc.1` vorgesehen.
Nutze für diese Ausgabe nicht `releases/latest`, da Vorabversionen dort nicht
als neueste stabile Veröffentlichung ausgewählt werden müssen.

Downloadzahlen gehören zu den hochgeladenen Release-Dateien. Sie sind über die
Release-API abrufbar und zählen Downloads, nicht erfolgreiche Installationen.
Ein Download-Badge ist optional und in diesem Stand noch nicht eingerichtet.

## 11. Forenpost veröffentlichen

Öffne `docs/FORUMPOST.bbcode.txt` oder `docs/FORUMPOST.md`. Ersetze:

- `[[REPO_URL]]`: tatsächliche Repo-Startseite.
- `[[START_URL]]`: `https://github.com/DEIN-ACCOUNT/dahua-kit/blob/main/docs/start-here.md`.
- `[[RELEASE_URL]]`: fester Link aus Abschnitt 10.

Öffne alle drei Links ohne Anmeldung. Stimme den Text mit dem tatsächlichen
Prüf-/Downloadstand ab. Dann den Beitrag im vorgesehenen IP-Phone-Forum-Thread
einfügen, Vorschau prüfen und absenden. Firmware nicht zusätzlich als zweite,
unabhängig gepflegte Forenkopie anhängen; der feste Release-Link bleibt die Quelle.

## 12. Später neue Modelle oder Firmware ergänzen

1. Issue eröffnen und vollständige Modell-/Hardwareidentität erfassen.
2. Eigenen Geräteordner nach `docs/adding-models.md` anlegen oder die passende
   vorhandene Variante ergänzen.
3. Herkunft, Rechte, Original-/Custom-Version, Hashes und Prüfstatus dokumentieren.
4. Quellen/Metadaten als Pull Request prüfen. Die bestehende Referenz nicht überschreiben.
5. Neue große Downloads als eindeutig modellbezogene Assets eines neuen Releases
   hochladen. Keine alten Dateien unter derselben Versionsnummer austauschen.
6. Katalog erst mit tatsächlich existierenden Downloadlinks aktualisieren.

Firmware sammeln bedeutet nicht, alle Modelle als unterstützt auszuweisen.
Der Katalog kann einen Kandidaten, eine Originalfirmware und einen praktisch
geprüften Custom-Aufbau getrennt darstellen.

## 13. Alternative: Veröffentlichung per Terminal

Nur diesen Weg verwenden, wenn du Abschnitt 3–5 mit Desktop nicht benutzt hast.
Git und GitHub CLI müssen installiert sein. Arbeite im frisch entpackten,
vorbereiteten Ordner `dahua-kit`, niemals im privaten Gesamtprojekt.

Öffne zuerst `gh auth login`, wähle GitHub.com, HTTPS und die Browseranmeldung.
Kopiere keine Tokens in diese Anleitung. Ersetze vor den folgenden Befehlen
die beiden Identitätsplatzhalter durch deine öffentliche Identität:

```bash
git init -b main
git config --local user.name 'DEIN_OEFFENTLICHER_NAME'
git config --local user.email 'DEINE_GITHUB_NOREPLY_ADRESSE'
git config --local core.autocrlf false
python3 tools/check-catalog.py
git add .
git diff --cached --stat
git diff --cached --check
git commit -m 'Initial dahua-kit catalogue and reference kit'
git log -1 --format=fuller
```

Prüfe Identität und Dateiliste. Der folgende Befehl erzeugt ein privates Repo
im angemeldeten persönlichen Konto und lädt den Stand hoch:

```bash
gh repo create dahua-kit --private --source=. --remote=origin --push
```

Für eine Organisation verwende stattdessen den Namen `ORGANISATION/dahua-kit`.
Führe nicht beide Varianten aus. Weiter bei Abschnitt 6.
[GitHub CLI: repo create](https://cli.github.com/manual/gh_repo_create).

Eine eigenständige GitHub-Pages-Webseite ist optional. Der vorliegende Stand
liefert ein vollständig navigierbares GitHub-Handbuch und den Wiki-Wegweiser;
es wurde kein Pages-Build eingerichtet. Ein bloßes Aktivieren von `/docs` würde
die Modell-/Paketdateien außerhalb dieses Ordners nicht automatisch mitliefern.
