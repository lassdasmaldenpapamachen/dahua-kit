#!/usr/bin/env python3
"""Ask once, retain one private profile; never connect to or flash devices."""
import argparse
import getpass
import json
from pathlib import Path
from profile import ROOT, load, save, validate

def ask(label, value, secret=False):
    prompt = label + (' [Enter = unverändert]' if secret else f' [{value}]') + ': '
    entered = (getpass.getpass(prompt) if secret else input(prompt)).strip()
    return entered or value

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',default='private/profile.json')
    parser.add_argument('--example',action='store_true',help='Create example without prompting; never use its fake UUIDs for deployment')
    args=parser.parse_args()
    path=Path(args.output)
    p=load(path if path.exists() else ROOT/'examples/profile.json')
    if not args.example:
        print('Einmalige Installationserfassung. Passwörter werden verdeckt gelesen. Hardware-Identität folgt per read-only Inventur.')
        for k in ['domain','ha_ip','gateway','tailnet_ip','recovery_interface']:
            p['network'][k]=ask('Netzwerk '+k,p['network'][k])
        for d in p['doors']+p['rooms']:
            for k in ['title','number','ip']+(['contact','wifi_ip'] if 'contact' in d else []):
                d[k]=ask(d['key']+' '+k,d.get(k,''))
        for u in p['users']:
            for k in ['name','ha_id','endpoint','notify']:
                u[k]=ask(u['floor']+' '+k,u[k])
        p['owner']=ask('HA-ID des Eigentümers mit Zugriff auf alle Etagen',p['users'][0]['ha_id'])
        p['house_number']=ask('Hausrufnummer',p['house_number'])
        p['sos_number']=ask('SOS ruft alle anderen Innenstationen und App-Nutzer. SOS-Nummer',p['sos_number'])
        for k in ['sip','admin','ami']:
            p['credentials'][k]=ask(k+' Kennwort (öffentliche Erststartwerte siehe README)',p['credentials'][k],True)
        p['wifi']['ssid']=ask('Optionales WLAN SSID',p['wifi']['ssid'])
        if p['wifi']['ssid']:
            p['wifi']['password']=ask('WLAN Passphrase',p['wifi']['password'],True)
        camera=p.setdefault('camera',{'enabled':False,'name':'Kamera Garten','ip':'192.168.50.90','username':'viewer','password':'','rtsp':''})
        camera['enabled']=ask('Zusätzliche ONVIF-Kamera am VTH und in der Aufnahmefunktion aktivieren? ja/nein','ja' if camera['enabled'] else 'nein').lower()=='ja'
        if camera['enabled']:
            for k in ['name','ip','username','password','rtsp']:
                camera[k]=ask('IP-Kamera '+k,camera[k],k in ('password','rtsp'))
    validate(p);save(path,p)
    print('Profil gespeichert:',path,'(0600). Noch keine Geräteänderung.')

if __name__=='__main__':main()
