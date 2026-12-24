#!/usr/bin/env python3
"""Reproduce the complete native-program delta from the exact vendor ELF."""
import argparse
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path
from profile import ROOT, require
from firmware import archive
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',default='build/sonia-ui-base');args=parser.parse_args()
recipe=json.loads((ROOT/'source/native/sonia-patches.json').read_text())
z=archive(ROOT/'firmware/inputs/vth-vendor.bin')
with tempfile.TemporaryDirectory() as td:
    t=Path(td);fs=t/'user.squashfs';fs.write_bytes(z.read('user-x.cramfs.img')[64:])
    packed=t/'sonia.7za';packed.write_bytes(subprocess.check_output(['7z','e','-so',str(fs),'bin/sonia.7za']))
    original=subprocess.check_output(['7z','e','-so',str(packed),'sonia'])
require(hashlib.sha256(original).hexdigest()==recipe['source_sha256'],'Unknown vendor program')
result=bytearray(original)
for patch in recipe['patches']:
    start=patch['offset'];old=bytes.fromhex(patch['before']);new=bytes.fromhex(patch['after'])
    require(len(old)==len(new) and original[start:start+len(old)]==old,'Patch precondition failed')
    result[start:start+len(new)]=new
require(hashlib.sha256(result).hexdigest()==recipe['result_sha256'],'Reproduction hash differs')
path=Path(args.output);path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(result)
print('Native UI program reproduced:',recipe['result_sha256'])
