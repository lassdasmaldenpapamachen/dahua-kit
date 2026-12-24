"""Validate all pilot/rollback partitions before any network or PoE action."""
import hashlib,json,struct,zlib

REGIONS = {
 'kernel': (0x02080000,0x02280000),
 'romfs': (0x02280000,0x02580000),
 'gui': (0x02580000,0x02880000),
 'user': (0x029e0000,0x033e0000),
 'data': (0x033e0000,0x035e0000),
}
PREFIX = {'probe':'c','flash':'c','restore':'s','rollback':'b'}

def validate_partition(data,part):
 if len(data)<64:raise ValueError('Truncated partition: '+part)
 magic,hcrc,_,size,start,end,dcrc=struct.unpack_from('>7I',data)
 if magic!=0x27051956 or size!=len(data)-64:raise ValueError('Invalid header: '+part)
 if (start,end)!=REGIONS[part] or size>end-start:raise ValueError('Wrong flash region: '+part)
 head=bytearray(data[:64]);struct.pack_into('>I',head,4,0)
 if zlib.crc32(head)&0xffffffff!=hcrc:raise ValueError('Header CRC: '+part)
 if zlib.crc32(data[64:])&0xffffffff!=dcrc:raise ValueError('Payload CRC: '+part)

def prepare(root,mode):
 if mode not in PREFIX:raise ValueError('Unknown mode')
 manifest=json.loads((root/'manifest.json').read_text())
 expected={prefix+'-'+part+'-x.cramfs.img' for prefix in 'csb' for part in REGIONS}
 if set(manifest)!=expected:raise ValueError('Incomplete or unexpected partition set')
 files={}
 for name,meta in manifest.items():
  data=(root/name).read_bytes()
  if len(data)!=meta['size'] or hashlib.sha256(data).hexdigest()!=meta['sha256']:
   raise ValueError('Manifest mismatch: '+name)
  validate_partition(data,name.split('-')[1])
  if name.startswith(PREFIX[mode]+'-'):files[name.encode()]=data
 if mode=='probe':
  commands=['tftp 81a00000 c-kernel-x.cramfs.img','iminfo 81a00000',
   'tftp 81a00000 .RAM_CHECK_OK','tftp 81a00000 .INTENTIONAL_MISSING','tftp 81a00000 .MUST_NOT_RUN']
 else:
  commands=[]
  for part in REGIONS:
   commands.extend(['tftp 81a00000 '+PREFIX[mode]+'-'+part+'-x.cramfs.img','flwrite'])
  commands.append('tftp 81a00000 .ALL_WRITES_RETURNED_OK')
 return files,commands
