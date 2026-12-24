#!/usr/bin/env python3
"""Read an existing device credential securely; does not change any password."""
import argparse
import getpass
from profile import save
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('file');args=parser.parse_args()
username=input('Geräte-Netzwerkbenutzer [admin]: ').strip() or 'admin'
password=getpass.getpass('Vorhandenes Geräte-Netzwerkkennwort (kein SIP-Kennwort, kein Display-PIN): ')
if not password:raise SystemExit('Empty credential rejected')
save(args.file,{'username':username,'password':password})
print('Privat gespeichert. Optional mit SOPS verschlüsseln; siehe docs/02-vorbereitung.md.')
