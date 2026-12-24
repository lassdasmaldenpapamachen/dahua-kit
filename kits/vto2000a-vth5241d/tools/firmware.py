#!/usr/bin/env python3
"""Offline exact-model image builder. Does not open sockets or run a flasher."""
import argparse
import copy
import hashlib
import io
import json
import os
import shutil
import struct
import subprocess
import tempfile
import zipfile
from pathlib import Path
from profile import ROOT, load, require, save
from cramfs import wrap
from partition_checks import REGIONS as VTH_REGIONS, validate_partition as validate_vth
from vto_partition_checks import REGIONS as VTO_REGIONS, validate_partition as validate_vto

SONIA_SHA = '035a6a88613a0b4a5af7be596b2cdf863104c5ee8be5e92a5bf80fee2e0dd141'
SOS_OFFSET = 0xefe58c
SOS_POINTERS = [0x3a80c4,0x3bc578,0x3bdaec,0x403c5c,0x4045b8,0x41191c,0x428d04,0x42c770]
STAMP = 1637928066
sha = lambda b: hashlib.sha256(b).hexdigest()

def archive(path):
    raw=Path(path).read_bytes()
    require(raw[:2]==b'DH','Not a Dahua ZIP container')
    z=zipfile.ZipFile(io.BytesIO(b'PK'+raw[2:]))
    require(z.testzip() is None,'Corrupt ZIP payload')
    return z

def listing(path):
    text=subprocess.check_output(['7z','l','-slt',str(path)],text=True)
    require('File System = SquashFS 3.1' in text and 'Cluster Size = 131072' in text,'Wrong filesystem/version/block size')
    result={}
    for section in text.split('----------\n',1)[1].split('\n\n'):
        row=dict(line.split(' = ',1) for line in section.splitlines() if ' = ' in line)
        if 'Path' in row:result[row['Path']]=row
    return result

def patch_sonia(data, sos):
    require(sha(data)==SONIA_SHA,'Unrecognized Sonia binary; never guess offsets')
    require(data[SOS_OFFSET:SOS_OFFSET+5]==b'5678\0','SOS literal mismatch')
    for va in SOS_POINTERS:
        require(struct.unpack_from('<I',data,va-0x8000)[0]==SOS_OFFSET+0x8000,'SOS pointer mismatch')
    for va in [0x3a7e24,0x3bc300,0x3bd470]:
        require(data[va-0x8000:va-0x8000+4]==bytes.fromhex('1d0000ea'),'SOS external override patch missing')
    require(data[0xd9a47c-0x8000:0xd9a47c-0x8000+7]==b'888888\0','Project PIN literal differs')
    result=bytearray(data);result[SOS_OFFSET:SOS_OFFSET+4]=sos.encode()
    require(len(result)==len(data),'ELF length changed')
    return bytes(result)

def user_partition(original, sos, build_dir):
    with tempfile.TemporaryDirectory(prefix='intercom-fw-',dir=build_dir) as td:
        t=Path(td);oldfs=t/'old.squashfs';oldfs.write_bytes(original[64:]);before=listing(oldfs)
        tree=t/'tree';tree.mkdir()
        subprocess.run(['7z','x','-y','-o'+str(tree),str(oldfs)],check=True,stdout=subprocess.DEVNULL)
        packed=tree/'bin/sonia.7za'
        original_sonia=subprocess.check_output(['7z','e','-so',str(packed),'sonia'])
        sonia=patch_sonia(original_sonia,sos)
        inner=t/'sonia';inner.write_bytes(sonia);inner.chmod(0o755);os.utime(inner,(STAMP,STAMP))
        new_archive=t/'new.7za'
        subprocess.run(['7z','a','-t7z','-m0=BCJ','-m1=LZMA:d=24','-ms=off','-mtc=off','-mta=off',str(new_archive),'sonia'],cwd=t,check=True,stdout=subprocess.DEVNULL)
        info=packed.stat();packed.write_bytes(new_archive.read_bytes());os.utime(packed,ns=(info.st_atime_ns,info.st_mtime_ns))
        require(subprocess.check_output(['7z','e','-so',str(packed),'sonia'])==sonia,'Sonia archive roundtrip failed')
        # 7z does not preserve every directory timestamp; restore all recorded timestamps.
        from datetime import datetime
        for name,row in sorted(before.items(),key=lambda x:-len(x[0])):
            path=tree/name
            if not path.is_symlink() and row.get('Modified'):
                stamp=datetime.strptime(row['Modified'].split('.')[0],'%Y-%m-%d %H:%M:%S').timestamp()
                os.utime(path,(stamp,stamp))
        # 7z does not list the root inode. Normalize its extracted directory mtime
        # so identical profiles do not acquire a different image on each run.
        os.utime(tree,(STAMP,STAMP))
        newfs=t/'new.squashfs'
        subprocess.run([str(ROOT/'source/squashfs-tools/mksquashfs'),str(tree),str(newfs),'-noappend','-b','131072','-processors','1','-force-uid','1165321','-force-gid','1000513'],check=True,stdout=subprocess.DEVNULL,env={**os.environ,'SOURCE_DATE_EPOCH':str(STAMP)})
        after=listing(newfs);require(before.keys()==after.keys(),'Filesystem entries changed')
        for name,row in before.items():
            for key in ['Folder','Modified','Mode','User ID','Group ID','Symbolic Link','Hard Link']:
                require(row.get(key)==after[name].get(key),'Metadata changed: '+name+' '+key)
            if row['Folder']=='-' and name!='bin/sonia.7za':
                require(subprocess.check_output(['7z','e','-so',str(oldfs),name])==subprocess.check_output(['7z','e','-so',str(newfs),name]),'Unrelated file changed: '+name)
        result,limits=wrap(original,newfs.read_bytes());validate_vth(result,'user')
        return result,{'entries_checked':len(before),'sonia_sha256':sha(sonia),'limits':limits}

def build(profile, output):
    p=load(profile);out=Path(output).resolve();out.mkdir(parents=True,exist_ok=True)
    inputs=ROOT/'firmware/inputs';manifest=json.loads((inputs/'manifest.json').read_text())
    for name,row in manifest.items():
        data=(inputs/name).read_bytes()
        require(len(data)==row['bytes'] and sha(data)==row['sha256'],'Input hash mismatch: '+name)
    if not (ROOT/'source/squashfs-tools/mksquashfs').exists():
        subprocess.run(['make','-C',str(ROOT/'source/squashfs-tools'),'mksquashfs'],check=True)
    vth=archive(inputs/'vth-ui-base.bin')
    new_user,proof=user_partition(vth.read('user-x.cramfs.img'),p['sos_number'],out)
    image=out/'Intercom_VTH5241D_1.10.bin'
    with zipfile.ZipFile(image,'w') as z:
        for info in vth.infolist():z.writestr(copy.copy(info),new_user if info.filename=='user-x.cramfs.img' else vth.read(info))
    raw=image.read_bytes();image.write_bytes(b'DH'+raw[2:])
    custom_vth=archive(image)
    vto_kernel=archive(inputs/'vto-kernel-base.bin');vto_data=archive(inputs/'vto-german-data.bin')
    vto_image=out/'Intercom_VTO2000A_1.00.bin'
    # Preserve the source ZIP metadata and all original unmodified members.
    # Recovery permits only kernel+data even if this container has other members.
    with zipfile.ZipFile(vto_image,'w') as z:
        for info in vto_kernel.infolist():
            data=vto_data.read(info.filename) if info.filename=='data-x.cramfs.img' else vto_kernel.read(info)
            z.writestr(copy.copy(info),data)
    raw=vto_image.read_bytes();vto_image.write_bytes(b'DH'+raw[2:])
    families=[('vth',VTH_REGIONS,validate_vth,archive(inputs/'vth-vendor.bin'),custom_vth),
              ('vto',VTO_REGIONS,validate_vto,archive(inputs/'vto-vendor.bin'),archive(vto_image))]
    for family,regions,check,vendor,custom in families:
        stage=out/family;stage.mkdir(exist_ok=True);parts={}
        for kind,z in [('vendor',vendor),('custom',custom)]:
            for part in regions:
                name=part+'-x.cramfs.img';data=z.read(name);check(data,part)
                name=kind+'-'+name;(stage/name).write_bytes(data)
                parts[name]={'bytes':len(data),'sha256':sha(data)}
        save(stage/'manifest.json',{'family':family,'partitions':parts})
    report={'status':'OFFLINE_VERIFIED_PHYSICAL_ACCEPTANCE_REQUIRED','sos_number':p['sos_number'],
            'profile_sha256':sha(Path(profile).read_bytes()),'vth_user':proof,
            'images':{f.name:sha(f.read_bytes()) for f in [image,vto_image]},
            'names_contacts_credentials':'Provision separately from the same profile; persistent configuration is not overwritten by these firmware images.',
            'project_pin_changed':False,'vendor_signature_valid_for_custom':False}
    save(out/'build-report.json',report)
    print(json.dumps({'status':report['status'],'output':str(out),'images':report['images']}))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('profile');parser.add_argument('--output',default='build/firmware')
    args=parser.parse_args();build(args.profile,args.output)
