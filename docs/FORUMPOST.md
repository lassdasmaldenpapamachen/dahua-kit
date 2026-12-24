<!-- ENTWURF: Erst nach tatsächlicher Veröffentlichung verwenden.
Alle drei Links und die Verfügbarkeit der angekündigten Inhalte vor dem Posten prüfen. -->

Hallo zusammen,

falls du deine ältere Dahua-/Goliath-Anlage endlich auf SIP und Home Assistant
bringen möchtest: Hier ist ein dokumentierter Weg für **VTO2000A und VTH5241D**.

Den Thread hatte ich vor Jahren gespeichert. Der Plan war, meine zwei VTOs und
drei VTHs irgendwann umzubauen. Nachdem ich von Goliath/Avaloid nach rund
zweieinhalb Jahren die angefragten Firmwares nicht mehr bekommen hatte, war
die Motivation jedenfalls da. „Irgendwann“ hat trotzdem etwas gedauert. 🙂

Jetzt läuft der Aufbau. Über gut drei Wochen sind mit KI-Unterstützung
Firmwareanpassungen, Werkzeuge und eine ausführliche Anleitung entstanden.
Meine Arbeit, der KI Schweiß — und viele echte Tests an der Anlage.

**Was du damit bekommst:**

- Eine deutlich überarbeitete **native Oberfläche am VTH**.
- Kurze, schlichte **deutsche VTO-Ansagen mit männlicher Stimme**.
- **Home Assistant mit SIP, Livevideo und großer Anrufansicht**: annehmen,
  auflegen und Mikrofon stummschalten. Beim Annehmen am Handy verstummen die
  übrigen klingelnden Gegenstellen.
- **Fotos und Kameraclips auf HA speichern**, ausgelöst am Handy oder VTH.
- Kontakte, Hausruf, internen SOS-Sammelruf und eine **zusätzliche IP-Kamera am VTH**.
- **Privaten Fernzugriff über Tailscale und HTTPS**. Cloudflare übernimmt in
  diesem Aufbau DNS; eine öffentliche SIP-Portfreigabe brauchst du dafür nicht.

Damit du die ganzen Umwege nicht wiederholen musst, sind Quellen, Werkzeuge
und Handbuch im Projekt **dahua-kit** gemeinsam auf GitHub organisiert. Der Einstieg führt dich durch
Hardwareprüfung, Sicherung, Original-SIP, Custom-Flash und anschließend HA und
Fernzugriff. PoE und externe Stromversorgung sind getrennt erklärt. Namen und
Rufnummern gibst du einmal in ein lokales Profil ein; die Beispiele beginnen
bei **1001**. Die öffentlichen Erststartkennwörter sind ausdrücklich dokumentiert.

Du kannst die Schritte selbst durchgehen oder einen lokalen KI-Assistenten
mit dem mitgelieferten Startprompt und der **AGENTS.md** arbeiten lassen. Er
führt dich durch die Vorbereitung und fragt gezielt nach Stromzyklen und
Hörtests. Git-Kenntnisse brauchst du für den Installationsdownload nicht.

Der genaue Geräteumfang ist **VTO2000A Hardware 1.00 und VTH5241D Hardware 1.10,
jeweils dm365**. Das ist kein Universalimage für alle VTO/VTH. Der Generator
bildet derzeit noch die Referenz mit **2 VTO, 3 VTH und 5 HA-Benutzern** ab.
Die öffentlichen Beispielbuilds sind offline geprüft; ihre eigene physische
Abnahme steht noch aus. Bitte beachte den Prüfstatus des Releases. Die
HA-Anrufansicht ist auch kein nativer Android-/iOS-Telefonieersatz.

**Projekt und Quellen:** https://github.com/lassdasmaldenpapamachen/dahua-kit

**Hier anfangen / Handbuch:** https://github.com/lassdasmaldenpapamachen/dahua-kit/blob/main/docs/start-here.md

**Versionierter Download und Prüfsummen:** https://github.com/lassdasmaldenpapamachen/dahua-kit/releases/tag/v1.1.0-rc.1

Danke an alle hier, die über die Jahre Grundlagen und Erfahrungen gesammelt
haben. Wenn du Verbesserungen, verständlichere Anleitungen oder Tests mitbringen
möchtest: sehr gerne. Fragen passen in Discussions, Fehler und Wünsche in
Issues, Änderungen als Pull Request. Auch ohne Programmierkenntnisse hilft
dein nachvollziehbarer Nachbaubericht — bitte ohne private Zugangsdaten oder Aufnahmen.

Probier den dokumentierten Weg aus und hilf mit, den nächsten Nachbau einfacher zu machen.
