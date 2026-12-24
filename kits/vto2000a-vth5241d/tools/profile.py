"""One profile for native devices, PBX, HA and firmware. No network access."""
import ipaddress
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def require(condition, message):
    if not condition:
        raise ValueError(message)

def load(path):
    p = json.loads(Path(path).read_text())
    validate(p)
    return p

def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Private outputs never inherit permissive permissions from an existing file.
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w') as f:
        os.fchmod(f.fileno(), 0o600)
        json.dump(value, f, ensure_ascii=False, indent=2)
        f.write('\n')

def validate(p):
    require(p.get('schema_version') == 1, 'Unsupported profile version')
    require(len(p['rooms']) == 3 and len(p['doors']) == 2 and len(p['users']) == 5,
            'This reference release supports 2 doors, 3 rooms, 5 HA user slots')
    require([r['key'] for r in p['rooms']] == ['r1', 'r2', 'r3'], 'Room order must be r1/r2/r3')
    require([r['key'] for r in p['doors']] == ['sw', 'ne'], 'Door keys must be sw/ne')
    # Text enters native UTF-8 fields, Python/JS string literals and Asterisk configs.
    # Reject syntax characters rather than applying one incorrect escape rule to every format.
    def label(value):
        require(isinstance(value, str) and 0 < len(value.encode()) <= 48, 'Labels: 1..48 UTF-8 bytes')
        require(all(c.isalnum() or c in ' &._-' for c in value), 'Label contains unsupported punctuation')
    numbers = [r['number'] for r in p['rooms']+p['doors']] + [p['house_number'], p['sos_number']]
    require(all(re.fullmatch(r'[1-9][0-9]{3}', x or '') for x in numbers), 'Numbers must be four digits, no leading zero')
    require(len(set(numbers)) == len(numbers), 'Duplicate dial numbers')
    devices = p['rooms']+p['doors']
    addresses = []
    for d in devices:
        label(d['title'])
        ipaddress.IPv4Address(d['ip']);addresses.append(d['ip'])
        if d.get('wifi_ip'):
            ipaddress.IPv4Address(d['wifi_ip']);addresses.append(d['wifi_ip'])
        if d.get('mac'):
            require(bool(re.fullmatch(r'(?:[0-9a-f]{2}:){5}[0-9a-f]{2}', d['mac'])), 'Invalid LAN MAC')
        if d.get('serial_hash'):
            require(bool(re.fullmatch(r'[0-9a-f]{12}', d['serial_hash'])), 'Serial hash: first 12 SHA256 hex characters')
        if 'contact' in d:label(d['contact'])
    require(len(addresses) == len(set(addresses)), 'LAN/WLAN addresses must be unique')
    for key in ['ha_ip', 'gateway', 'tailnet_ip']:
        ipaddress.IPv4Address(p['network'][key])
    require(ipaddress.IPv4Address(p['network']['tailnet_ip']) in ipaddress.ip_network('100.64.0.0/10'), 'Tailnet IPv4 outside 100.64/10')
    require(bool(re.fullmatch(r'[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?',p['network']['domain'])), 'Invalid DNS name')
    require(bool(re.fullmatch(r'[a-zA-Z0-9_.-]+',p['network']['recovery_interface'])), 'Invalid interface')
    require(bool(re.fullmatch(r'[A-Za-z0-9]{8,14}',p['credentials']['sip'])), 'SIP password must be 8..14 ASCII letters/digits')
    for key in ['admin', 'ami']:
        require(bool(re.fullmatch(r'[A-Za-z0-9!_.-]{8,32}',p['credentials'][key])), 'Unsupported credential format: '+key)
    for u in p['users']:
        label(u['name'])
        require(u['floor'] in ('r1','r2','r3'), 'Unknown user floor')
        require(bool(re.fullmatch(r'[0-9a-f]{32}',u['ha_id'])), 'HA ID must be the 32-character internal UUID')
        require(bool(re.fullmatch(r'[a-z][a-z0-9-]{1,39}',u['endpoint'])), 'Invalid browser endpoint')
        require(not u['notify'] or bool(re.fullmatch(r'mobile_app_[a-z0-9_]+',u['notify'])), 'Invalid Companion service')
    require([u['floor'] for u in p['users']] == ['r1','r1','r2','r2','r3'], 'User slot floors: r1,r1,r2,r2,r3')
    require(len({u['ha_id'] for u in p['users']}) == 5, 'Each HA user needs a unique UUID')
    require(len({u['endpoint'] for u in p['users']}) == 5, 'Each HA user needs a unique SIP identity')
    require(p['owner'] in [u['ha_id'] for u in p['users']], 'Owner must be a configured HA user')
    require(len(p['wifi']['ssid'].encode()) <= 32, 'SSID too long')
    require(not p['wifi']['password'] or 8 <= len(p['wifi']['password']) <= 63, 'WPA passphrase length')
    require(not p['wifi']['ssid'] or bool(p['wifi']['password']),'SSID requires a passphrase')
    camera=p.get('camera',{})
    if camera.get('enabled'):
        label(camera['name']);ipaddress.IPv4Address(camera['ip'])
        require(bool(camera['username'] and camera['password']), 'Camera credentials required')
        require(camera['rtsp'].startswith('rtsp://') and '\n' not in camera['rtsp'],'Camera RTSP URL required')

def tokens(p):
    out = {'DOMAIN':p['network']['domain'],'HA_IP':p['network']['ha_ip'],
           'GATEWAY':p['network']['gateway'],'TAILNET_IP':p['network']['tailnet_ip'],
           'HOUSE_NUMBER':p['house_number'],'SOS_NUMBER':p['sos_number'],
           'SIP_PASSWORD':p['credentials']['sip'],'ADMIN_PASSWORD':p['credentials']['admin']}
    for family, entries in [('R',p['rooms']),('D',p['doors'])]:
        for i, d in enumerate(entries, 1):
            for key in ['title','number','ip','contact']:
                if key in d:out[f'{family}{i}_{key.upper()}']=d[key]
    for i, u in enumerate(p['users'], 1):
        out.update({f'USER{i}_ID':u['ha_id'],f'USER{i}_ENDPOINT':u['endpoint'],
                    f'USER{i}_INCOMING':u['endpoint']+'-in',f'USER{i}_NOTIFY':u['notify'],
                    f'USER{i}_NAME':u['name'],f'USER{i}_DISPLAY':u['name']+' · '+u['floor'].upper()})
    return out

def render(text, p):
    values = tokens(p)
    return re.sub(r'@([A-Z][A-Z0-9_]+)@', lambda m: values[m[1]], text)
