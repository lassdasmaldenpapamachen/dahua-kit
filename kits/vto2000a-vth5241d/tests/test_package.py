"""Offline behavior/guard tests. No network or physical devices are touched."""
import copy
import hashlib
import importlib.util
import json
import re
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import profile as profiles
import render
import firmware
import boot_plan
import device

def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

class ProfileAndRender(unittest.TestCase):
    def setUp(self):self.p=profiles.load(ROOT/'examples/profile.json')

    def test_bad_profile_boundaries(self):
        for change in [lambda p:p['rooms'][0].update(number='1098'),
                       lambda p:p['users'][1].update(ha_id=p['users'][0]['ha_id']),
                       lambda p:p['credentials'].update(sip='a'*15),
                       lambda p:p['doors'][0].update(title="Bad';code"),
                       lambda p:p['rooms'][1].update(wifi_ip=p['rooms'][0]['ip'])]:
            p=copy.deepcopy(self.p);change(p)
            with self.assertRaises(ValueError):profiles.validate(p)

    def test_two_profiles_every_user_and_no_token_leaks(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            for idx in [0,1]:
                p=copy.deepcopy(self.p)
                if idx:
                    for i,r in enumerate(p['rooms']):r.update(number=str(4101+i),title='Wohnung Neu '+str(i),contact='Person '+str(i))
                    for i,d in enumerate(p['doors']):d.update(number=str(5101+i),title='Tor Neu '+str(i))
                    p.update(house_number='4199',sos_number='4198')
                    p['network']['domain']='door.example.net'
                    for i,u in enumerate(p['users']):u.update(endpoint='new-user-'+str(i),name='Nutzer '+str(i))
                path=root/f'p{idx}.json';profiles.save(path,p);out=root/f'out{idx}'
                render.build(path,out)
                browser=json.loads((out/'ha/jarvis-sip-pilot/browser-config.json').read_text())
                self.assertEqual(browser['door_extensions'],[d['number'] for d in p['doors']])
                for door in p['doors']:
                    self.assertEqual(browser['popup_config']['extensions'][door['number']]['name'],door['title'])
                self.assertEqual({u['extension'] for u in browser['users']},{u['endpoint'] for u in p['users']})
                scoped=module(out/'ha/custom_components/sip_core/scoped_config.py','scoped')
                pbx=(out/'pbx/pjsip-jarvis-browser.conf').read_text();dial=(out/'pbx/extensions-jarvis-house.conf').read_text()
                cfg=json.loads((out/'ha/jarvis_intercom.yaml').read_text())
                for u in p['users']:
                    selected=scoped.select_user_config(browser,u['ha_id'])
                    self.assertEqual(len(selected['users']),1)
                    self.assertEqual(selected['users'][0]['extension'],u['endpoint'])
                    self.assertIn('['+u['endpoint']+']',pbx)
                    self.assertIn('callerid="'+u['name']+' - Intercom"',pbx)
                    self.assertIn(u['endpoint']+'-in',dial)
                    self.assertEqual(cfg['users'][u['ha_id']],u['floor'])
                with self.assertRaises(PermissionError):scoped.select_user_config(browser,'unknown')
                for f in out.rglob('*'):
                    if f.is_file() and f.suffix in ('.py','.js','.json','.yaml','.conf'):
                        self.assertIsNone(re.search(r'@[A-Z][A-Z0-9_]+@',f.read_text()),str(f))
                self.assertIn('const calls=this.rows;', (out/'ha/www/jarvis/jarvis-call-history.js').read_text())
                self.assertIn(p['sos_number'],dial)
                for number in [r['number'] for r in p['rooms']+p['doors']]:self.assertIn(number,dial)

    def test_native_preserves_network_and_identity_fields(self):
        p=self.p;d=p['rooms'][1]
        before=json.loads((ROOT/'templates/native/vth-media.json').read_text())
        before.update(General={'MachineName':'Old','Unrelated':42},SIP={},
          VTHNumberInfo={'ShortNumber':'9902','MiddleNumber':'10119902','VirtualNumber':'10119902'},
          VTOInfo={'Vto00':{'Extra':'preserve'},'Vto01':{'Extra':'preserve'}},NTP={},
          Network={'eth0':{'PhysicalAddress':'02:00:00:00:00:02'},'DefaultInterface':'eth0'})
        original=copy.deepcopy(before);plan=device.desired_tables(p,d,'vth',before)
        self.assertEqual(before,original)
        self.assertNotIn('Network',plan)
        self.assertEqual(plan['General']['Unrelated'],42)
        self.assertEqual(plan['VTHNumberInfo']['MiddleNumber'],'10111002')
        self.assertEqual(plan['VTOInfo']['Vto00']['MiddleNumber'],'2001')
        self.assertEqual(plan['VTOInfo']['Vto00']['Extra'],'preserve')
        contacts=device.contact_records(p)
        self.assertEqual([r['VTShortNumber'] for r in contacts],['1001','1002','1003','1099'])

    def test_vto_button_layout_fails_closed(self):
        before=json.loads((ROOT/'templates/native/vto-media.json').read_text())
        before.update(General={},SIP={},VTOCall={},VTOBasicInfo={},VTOModuleLayout=[[]],NTP={})
        with self.assertRaises(ValueError):device.desired_tables(self.p,self.p['doors'][0],'vto',before)

class FirmwareGuards(unittest.TestCase):
    def test_recovery_dry_run_without_live_device(self):
        stage=ROOT/'firmware/example/vth'
        if not stage.exists():self.skipTest('Release stage absent')
        p=profiles.load(ROOT/'examples/profile.json')
        p['rooms'][1].update(mac='02:00:00:00:00:02',serial_hash='012345abcdef')
        with tempfile.TemporaryDirectory() as td:
            f=Path(td)/'profile.json';profiles.save(f,p)
            run=subprocess.run([sys.executable,str(ROOT/'tools/recovery.py'),str(f),'r2','probe','--stage',str(stage),'--dry-run'],capture_output=True,text=True,timeout=10)
            self.assertEqual(run.returncode,0,run.stderr)
            self.assertEqual(json.loads(run.stdout)['status'],'validated_no_network_changes')

    def test_unknown_sonia_is_rejected(self):
        with self.assertRaises(ValueError):firmware.patch_sonia(b'not the exact known program','1098')

    def test_partition_crc_and_bounds(self):
        import partition_checks as checks
        import zlib
        data=b'example payload';header=bytearray(64)
        struct.pack_into('>7I',header,0,0x27051956,0,0,len(data),*checks.REGIONS['kernel'],zlib.crc32(data))
        struct.pack_into('>I',header,4,zlib.crc32(header))
        checks.validate_partition(bytes(header)+data,'kernel')
        with self.assertRaises(ValueError):checks.validate_partition(bytes(header)+data+b'x','kernel')
        with self.assertRaises(ValueError):checks.validate_partition(bytes(header)+data[:-1]+b'X','kernel')
        with self.assertRaises(ValueError):checks.validate_partition(bytes(header)+data,'gui')

    def test_example_stages_and_ram_commands(self):
        for family in ['vth','vto']:
            stage=ROOT/'firmware/example'/family
            if not stage.exists():self.skipTest('Example stage installed during release assembly')
            files,commands=boot_plan.prepare(stage,'probe',family)
            self.assertFalse(any('flwrite' in c for c in commands))
            self.assertEqual(commands[-2:],[ 'tftp 81a00000 .INTENTIONAL_MISSING','tftp 81a00000 .MUST_NOT_RUN'])
            for mode in ['flash','restore']:
                files,commands=boot_plan.prepare(stage,mode,family)
                expected=5 if family=='vth' else 2
                self.assertEqual(commands.count('flwrite'),expected)
                self.assertEqual(len(files),expected)
                self.assertFalse(any('u-boot' in name.decode() or 'pd-' in name.decode() for name in files))

if __name__=='__main__':unittest.main()
