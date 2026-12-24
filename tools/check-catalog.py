#!/usr/bin/env python3
"""Validate local catalogue references only. No firmware or device operations."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def local_file(relative):
    path = (ROOT / relative).resolve()
    if not path.is_relative_to(ROOT) or not path.is_file():
        raise ValueError(f'Missing or out-of-tree file: {relative}')
    return path


def main():
    catalogue = json.loads(local_file('devices/catalog.json').read_text())
    if catalogue['schema_version'] != 1:
        raise ValueError('Unsupported catalogue schema')
    ids = set()
    for entry in catalogue['devices']:
        path = local_file(entry)
        device = json.loads(path.read_text())
        if device['schema_version'] != 1:
            raise ValueError('Unsupported device schema')
        if device['id'] in ids:
            raise ValueError('Duplicate device ID')
        ids.add(device['id'])
        expected = f"devices/{device['type']}/{device['model']}/hw-{device['hardware']}-{device['platform']}/device.json"
        if device['type'] not in ('vto', 'vth') or entry != expected:
            raise ValueError('Device identity does not match its directory')
        if device['status'] not in ('candidate', 'reference_deployed', 'physical_verified'):
            raise ValueError('Unknown device status')
        local_file(device['readme'])
        firmware = json.loads(local_file(device['firmware_catalog']).read_text())
        if firmware['schema_version'] != 1 or firmware['device_id'] != device['id']:
            raise ValueError('Firmware catalogue belongs to another device')
        for package in device['kits']:
            local_file(package + '/README.md')
            local_file(package + '/AGENTS.md')
        for image in firmware['images']:
            if not re.fullmatch(r'[0-9a-f]{64}', image['sha256']):
                raise ValueError('Invalid image SHA256')
            if image['kind'] not in ('vendor', 'custom'):
                raise ValueError('Unknown image kind')
            member = Path(image['archive_member'])
            if member.is_absolute() or '..' in member.parts:
                raise ValueError('Invalid archive member')
            for key in ('download_url', 'release_url'):
                if image.get(key) is not None and not image[key].startswith('https://'):
                    raise ValueError('Download references must be HTTPS or null')
    # Native font source assets also use .bin; whole firmware belongs in firmware/.
    forbidden = [p.relative_to(ROOT).as_posix() for p in (ROOT / 'kits').rglob('*')
                 if p.is_file() and (p.suffix.lower() in ('.pcap', '.pcapng')
                    or ('firmware' in p.relative_to(ROOT).parts and p.suffix.lower() in ('.bin', '.img'))
                    or p.stat().st_size > 25 * 1024 * 1024)]
    if forbidden:
        raise ValueError('Large firmware/private captures belong outside Git: ' + ', '.join(forbidden))
    print(f'Catalogue valid: {len(ids)} device variants. No firmware or physical device tests performed.')


if __name__ == '__main__':
    main()
