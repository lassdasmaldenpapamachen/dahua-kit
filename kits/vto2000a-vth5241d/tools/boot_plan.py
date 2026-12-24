"""Allowlisted partitions only; shared offline and live checks."""
import hashlib,json
from partition_checks import REGIONS,validate_partition
def prepare(root,mode,family='vth'):
 if mode not in ('probe','flash','restore'):raise ValueError('Unknown mode')
 if family=='vth':regions,validate=REGIONS,validate_partition
 elif family=='vto':
  from vto_partition_checks import REGIONS as regions,validate_partition as validate
 else:raise ValueError('Unknown hardware family')
 manifest=json.loads((root/'manifest.json').read_text())['partitions']
 expected={kind+'-'+part+'-x.cramfs.img' for kind in ('vendor','custom') for part in regions}
 if set(manifest)!=expected:raise ValueError('Unexpected partition set')
 files={}
 for name,meta in manifest.items():
  data=(root/name).read_bytes()
  if len(data)!=meta['bytes'] or hashlib.sha256(data).hexdigest()!=meta['sha256']:raise ValueError('Partition hash mismatch: '+name)
  validate(data,name.split('-')[1])
  if name.startswith('vendor-' if mode=='restore' else 'custom-'):files[name.encode()]=data
 if mode=='probe':
  commands=['tftp 81a00000 custom-kernel-x.cramfs.img','iminfo 81a00000','tftp 81a00000 .RAM_CHECK_OK','tftp 81a00000 .INTENTIONAL_MISSING','tftp 81a00000 .MUST_NOT_RUN']
 else:
  prefix='vendor' if mode=='restore' else 'custom'
  commands=[line for part in regions for line in ['tftp 81a00000 '+prefix+'-'+part+'-x.cramfs.img','flwrite']]+['tftp 81a00000 .ALL_WRITES_RETURNED_OK']
 return files,commands
