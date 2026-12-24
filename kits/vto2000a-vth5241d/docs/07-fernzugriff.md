# 07 — Tailscale, Cloudflare-DNS und HTTPS

## Zielbild

Dein Handy und HAOS müssen im **selben freigegebenen Tailnet** erreichbar sein.
Das auf dem Handy angemeldete Tailscale-Konto muss zu diesem Tailnet gehören
oder ausdrücklich Zugriff erhalten. Ein beliebiges privates Tailscale-Konto
reicht nicht. Gerätebezeichnung und Konto kontrollierst du in der Tailscale-
Verwaltung; es gibt im öffentlichen Paket kein festes Konto des Autors.

Die Beispiel-Domain `intercom.example.org` gehört dir nicht. Ersetze sie durch
eine eigene Domain. In Cloudflare legst du einen **DNS-only**-A-Eintrag auf die
HA-Tailscale-IP an. Im Beispiel ist das 100.100.10.10. Das ist eine private
CGNAT-/Tailnet-Adresse, kein öffentlich erreichbarer Webserver.

Cloudflares normaler Proxy ist für HTTP/HTTPS vorgesehen. Er transportiert
nicht einfach den hier benötigten RTP-UDP-Verkehr. Deshalb ist die graue
DNS-Wolke Teil dieses privaten Zugriffsmodells. Siehe
[DNS-only und Proxy-Status](https://developers.cloudflare.com/dns/proxy-status/)
und [Protokollgrenzen](https://developers.cloudflare.com/dns/proxy-status/use-cases/).

Im LAN kannst du dieselbe Domain per Split-DNS auf die HA-LAN-IP auflösen.
Prüfe dann beide Auflösungswege bewusst. Entferne widersprüchliche AAAA-Einträge
nicht blind, sondern kläre, ob dein IPv6-Pfad funktioniert. Die Referenz hier
ist ein geprüfter IPv4-Pfad.

## TLS-Zertifikat per DNS-01

Nutze ein öffentlich vertrauenswürdiges Zertifikat für deinen eigenen Namen.
DNS-01 erlaubt dessen Ausstellung ohne eine öffentliche Port-80-Freigabe.
Ein Cloudflare-API-Token wird auf die betreffende Zone und die nötige
DNS-Verwaltung begrenzt. Es gehört in die private Zertifikats-App-Konfiguration,
nicht in dieses Paket, den Browser oder den Forenpost.

Konfiguriere die HA-Let's-Encrypt-App für Cloudflare-DNS-01 entsprechend ihrer
zur installierten Version gehörenden Optionen. Erfolgskriterien sind
`/ssl/fullchain.pem`, `/ssl/privkey.pem`, der passende Subject Alternative Name,
eine vollständige Zertifikatskette und ein dokumentierter Erneuerungslauf.
Erzeuge keine geratenen Optionsschlüssel aus einer alten Anleitung.

Der tatsächlich verwendete Optionsaufbau war:

```yaml
domains:
  - intercom.example.org
email: deine-adresse@example.org
keyfile: privkey.pem
certfile: fullchain.pem
challenge: dns
dns:
  provider: dns-cloudflare
  cloudflare_api_token: HIER_NUR_LOKAL_DEINEN_TOKEN_EINTRAGEN
```

Ersetze Domain, Mailadresse und Token in der privaten App-Konfiguration.
Diese Beispielwerte funktionieren nicht als Anmeldung. Starte die Zertifikats-
App, prüfe die erfolgreiche Ausstellung und aktiviere deren vorgesehenen
Erneuerungsablauf. Prüfe dabei, ob NGINX das erneuerte Zertifikat tatsächlich
neu lädt; eine neue Datei allein beweist noch keine aktive neue TLS-Kette.

## NGINX auf HAOS

Die Referenz nutzt NGINX Home Assistant SSL proxy 4.5.1. Das generierte
`build/config/nginx/options.json` ist ein Optionsfragment. Die zusätzlichen
Dateien werden bei aktivierter Anpassung aus `/share` gelesen, wie in der
[NGINX-App-Dokumentation](https://github.com/home-assistant/addons/blob/master/nginx_proxy/DOCS.md)
beschrieben. Kopiere `nginx_proxy_default_intercom.conf` nach
`/share/nginx_proxy_default_intercom.conf`.

Das Fragment reicht ausschließlich `/sip/ws` an
`http://172.30.32.1:8088/ws` weiter und setzt die WebSocket-Upgrade-Header.
Der übrige HA-Proxy bleibt Aufgabe der App. Prüfe die interne Adresse in deiner
HAOS-Installation. Ein vom Beispiel abweichender Containeraufbau braucht eine
entsprechend kontrollierte Bindung.

HA benötigt `http.use_x_forwarded_for: true` und den tatsächlich verwendeten
NGINX-Proxy als trusted_proxy. Bevorzuge dessen überprüfte /32-Adresse;
übernimm nicht pauschal ein fremdes Subnetz. Erst HA-Konfigurationsprüfung,
dann Neustart, dann NGINX-Konfiguration prüfen/starten. Port 443 ist aktiv,
Port 80 wird für diesen DNS-01-Aufbau nicht benötigt. Im Router richtest du
keine öffentliche Weiterleitung für 443, 5060 oder RTP ein.

Teste HTTPS im LAN und mit Mobilfunk plus Tailscale. Die HA-App muss unter
diesem HTTPS-Namen angemeldet sein; ein privates ungesichertes HTTP-Ziel ist
kein gleichwertiger Mikrofon-/WebRTC-Kontext.

## Tailnet-Zugriff

`build/config/tailscale/grants.fragment.json` erlaubt einer selbst anzulegenden
Gruppe `group:intercom` die HA-Tailnet-IP auf TCP443 und UDP10000–10199.
Füge die tatsächlichen Mitglieder deiner Gruppe hinzu und integriere das
Fragment in deine bestehende Policy. **Grants sind additiv**: Eine vorhandene
breite Freigabe wird durch einen engeren Zusatz nicht entfernt. Prüfe die
effektiven Rechte mit Tailscales Policy-Tests. Siehe
[Tailscale Grants](https://tailscale.com/docs/features/access-control/grants).

Die VTO/VTH brauchen selbst keinen Tailscale-Client. Sie bleiben im lokalen
Gerätenetz und sprechen mit Asterisk/HA. Der Medienpfad des Handys endet an
HAOS. Ein Cloudflare-DNS-Eintrag ist keine VPN-Freigabe.

Praktische Reihenfolge: Tailscale-App auf HAOS installieren/starten, den dort
angezeigten Authentifizierungslink im gewünschten Tailnet bestätigen, die
zugewiesene IPv4 in das Profil übernehmen und neu rendern. Danach Tailscale am
Handy installieren, demselben freigegebenen Tailnet beitreten und den Tunnel
aktivieren. Erst jetzt HTTPS über Mobilfunk prüfen. Lege Mitgliedschaft,
eventuelle Gerätefreigabe und Ablauf des Geräteschlüssels bewusst fest; ein
später abgelaufener Schlüssel darf nicht als Firmwarefehler diagnostiziert werden.

## Belegter Sonderfall: HA-App stumm, Chrome-Echo funktioniert

In der Referenz mit Tailscale-App 0.30.7 existierte ein allgemeines DNAT von der
Tailnet-Adresse zur HA-LAN-Adresse. Dadurch antwortete Asterisk bei einer
bestimmten ICE-Kandidatenwahl mit abweichenden UDP-Quellports. Chrome-Echo
funktionierte, die Android-HA-WebView blieb stumm. Nach der engen NAT-Ausnahme
funktionierten App-Echo und der echte VTO-Ruf in beiden Richtungen.

Die generierte `ensure-rtp-nat.py` setzt gegebenenfalls an erster Stelle von
nat/PREROUTING ein RETURN für **tailscale0, genau deine Tailnet-IP/32 und
UDP10000:10199**. Sie ändert keine Filterfreigabe. Das ist kein universeller
„Tailscale-Audio-Fix“. Vor Installation prüfen:

1. Asterisk verwendet tatsächlich diesen RTP-Bereich und passende lokale Sockets.
2. Die genannte Tailnet-IP liegt wirklich auf `tailscale0` im Netzwerk-Namespace,
   in dem du das Skript ausführst.
3. Die problematische allgemeine DNAT-Regel existiert und betrifft diesen Pfad.
4. Eine kurze zielbezogene Paketprüfung belegt das Quellportproblem.

Nur bei diesem Befund legst du das Skript unter
`/config/jarvis-sip-pilot/ensure-rtp-nat.py` ab und führst es im passenden
Netzwerk-Namespace mit Firewallrechten aus. `--install` ergänzt einen
minütlichen Cron-Erhaltungscheck. In der Referenz lief dies im entsprechend
berechtigten SSH-App-Kontext. Es ist kein allgemeiner HA-Core-Python-Auftrag.

Nach Installation: Echo im Browser, Echo in HA-App, echter Ruf, danach
Asterisk-/Tailscale-/Host-Neustart prüfen. Regel genau einmal vorhanden?
Wiederherstellung: nur die identische, kommentierte RETURN-Regel und den
zugehörigen Cron-Eintrag entfernen; nicht die gesamte NAT-Tabelle löschen.

## Android und iPhone

Erlaube der HA-App das Mikrofon. Teste zuerst entsperrt mit offener Torseite,
dann App im Hintergrund, zuletzt gesperrtes Handy und Tipp auf die Meldung.
Der Stand enthält eine HA-Anrufansicht, keine garantierte native CallKit- oder
Android-Telefonieintegration. iOS kann andere Autoplay-/Mikrofon-/Hintergrund-
Grenzen haben. Die tatsächliche iPhone-Audioabnahme ist ein eigener Test und
darf nicht aus einem erfolgreichen Android- oder Chromium-Test abgeleitet werden.
