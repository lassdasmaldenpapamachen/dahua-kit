#!/usr/bin/env python3
"""Exact-model single-target recovery. Read docs/03-flash.md before arming."""
import socket,subprocess,time,select,struct,json,zlib
from pathlib import Path
import argparse,fcntl,hashlib,signal,sys,os
from profile import load,require
from device import RPC,identity,find_device
from boot_plan import prepare
added=[];sockets=[];raw_socket=None;capture=None;capture_log=None
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('profile');parser.add_argument('device',choices=['sw','ne','r1','r2','r3'])
parser.add_argument('mode',choices=['probe','flash','restore']);parser.add_argument('--stage',required=True)
parser.add_argument('--state',default='private/recovery');parser.add_argument('--seconds',type=int,default=240)
parser.add_argument('--dry-run',action='store_true');parser.add_argument('--armed',action='store_true')
args=parser.parse_args();require(30<=args.seconds<=600,'Window must be 30..600 seconds')
p=load(args.profile);family,d=find_device(p,args.device);iface=p['network']['recovery_interface']
target_device={'ip':d['ip'],'mac':d['mac'],'serial_hash':d['serial_hash']}
require(bool(d['mac'] and d['serial_hash']),'Record verified identity before recovery')
root=Path(args.stage).resolve();mode=args.mode
files,commands=prepare(root,mode,family)
manifest_sha=hashlib.sha256((root/'manifest.json').read_bytes()).hexdigest()
if args.dry_run:
 print(json.dumps({'status':'validated_no_network_changes','family':family,'commands':commands}));raise SystemExit(0)
require(args.armed,'Missing --armed: review hardware, backup, PoE voltage, switch port and zero active calls first')
require(os.geteuid()==0,'Recovery requires root for temporary addresses, neighbors and raw ARP')
os.umask(0o077);state=Path(args.state).resolve();state.mkdir(parents=True,exist_ok=True)
lockfile=open(state/'recovery.lock','a');fcntl.flock(lockfile,fcntl.LOCK_EX|fcntl.LOCK_NB)
proof=state/(args.device+'-probe-ok.json')
if mode in ('flash','restore'):
 evidence=json.loads(proof.read_text())
 require(evidence['device']==target_device and evidence['ram_check_ok'] and evidence['abort_ok'],'Missing successful target RAM probe')
 require(evidence['manifest_sha256']==manifest_sha and 0<=time.time()-evidence['time']<86400,'Probe stale or stage changed')
if mode!='restore':
 rpc=RPC(d['ip'],family,'admin',p['credentials']['admin'])
 try:
  observed=identity(rpc)
  require(observed['mac']==d['mac'] and observed['serial_hash']==d['serial_hash'],'Live identity mismatch')
 finally:rpc.close()
body=('MagicString:c016dcd6-cdeb-45df-9fd0-e821bf0e1e62\n'+'\n'.join(commands)+'\n').encode()
info=b'CRC:'+str(zlib.crc32(body)&0xffffffff).encode()+b'\n'+body
files.update({b'upgrade_info_7db780a713a4.txt':info,b'success.txt':b'',b'failed.txt':b'',b'.RAM_CHECK_OK':b'OK',b'.MUST_NOT_RUN':b'ERROR',b'.ALL_WRITES_RETURNED_OK':b'OK'})
served_control=False;completed=[]
active_path=state/(args.device+'-active.json')
def active_state(control):
 temp=active_path.with_suffix('.tmp')
 temp.write_text(json.dumps({'pid':os.getpid(),'device':args.device,'mode':mode,'ready_at':ready_at,'control_served':control}))
 temp.replace(active_path)

# Do not reuse another listener's addresses or an occupied bootloader address.
for address in ['192.168.1.1','192.168.254.254','192.168.1.108']:
 check=subprocess.run(['arping','-D','-q','-I',iface,'-c','2','-w','3',address],capture_output=True,timeout=5)
 assert check.returncode==0,'Recovery address conflict or probe error: '+address
for n in json.loads(subprocess.check_output(['ip','-j','neigh','show','to','192.168.1.108','dev',iface])):
 assert not n.get('lladdr'),'Existing bootloader neighbor; inspect before reuse'
def terminate(signum,frame):raise KeyboardInterrupt('Recovery interrupted')
signal.signal(signal.SIGTERM,terminate);signal.signal(signal.SIGHUP,terminate)

print('MODE',mode,'COMMANDS',commands,flush=True)
def serve(data,peer):
 global served_control,end
 if peer[0]!='192.168.1.108':return
 fields=data[2:].split(b'\0');name=fields[0]
 if name not in files or (name==b'upgrade_info_7db780a713a4.txt' and served_control):
  reject=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);reject.bind(('192.168.254.254',0));reject.sendto(b'\0\5\0\1Not offered\0',peer);reject.close();print('REJECT',name.decode(errors='replace'),flush=True);return
 if name==b'upgrade_info_7db780a713a4.txt':
  served_control=True
  if active_path.exists():active_state(True)
  # A late power-on must still leave a full bounded window for all five writes.
  if mode in ('flash','restore'):end=max(end,time.monotonic()+args.seconds)
 packet=files[name];opts=dict(zip(fields[2::2],fields[3::2]));blocksize=512;accepted=[]
 if b'blksize' in opts:
  blocksize=max(8,min(1468,int(opts[b'blksize'])));accepted.extend([b'blksize',str(blocksize).encode()])
 if b'timeout' in opts:accepted.extend([b'timeout',b'1'])
 t=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);t.bind(('192.168.254.254',0));t.settimeout(1)
 def exchange(payload,number):
  for _ in range(4):
   t.sendto(payload,peer)
   try:
    ack,sender=t.recvfrom(1024)
    if sender==peer and ack==struct.pack('!HH',4,number):return
   except socket.timeout:pass
  raise TimeoutError('No ACK '+str(number))
 try:
  if accepted:exchange(b'\0\6'+b'\0'.join(accepted)+b'\0',0)
  for i in range(len(packet)//blocksize+1):exchange(struct.pack('!HH',3,i+1)+packet[i*blocksize:(i+1)*blocksize],i+1)
  completed.append(name.decode());print('TRANSFER OK',name.decode(),len(packet),flush=True)
  if name==b'upgrade_info_7db780a713a4.txt':served_control=True
  if name in (b'success.txt',b'failed.txt'):end=min(end,time.monotonic()+10)
 except Exception as e:print('TRANSFER FAILED',name.decode(),str(e),flush=True)
 finally:t.close()

def run(args):subprocess.run(['ip']+args,check=True,capture_output=True)
try:
 for addr in ['192.168.1.1/32','192.168.254.254/32']:
  run(['addr','add',addr,'dev',iface]);added.append(['addr','del',addr,'dev',iface])
 run(['route','add','192.168.1.108/32','dev',iface,'scope','link','src','192.168.254.254']);added.append(['route','del','192.168.1.108/32','dev',iface])
 # Return traffic is pinned to this physical LAN MAC; other booting devices cannot receive these files.
 run(['neigh','add','192.168.1.108','lladdr',target_device['mac'],'nud','permanent','dev',iface]);added.append(['neigh','del','192.168.1.108','dev',iface])
 for port in [69,5002]:
  s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);s.bind(('192.168.254.254',port));sockets.append(s)
 capture_path=state/(args.device+'-'+mode+'-'+time.strftime('%Y%m%dT%H%M%SZ',time.gmtime())+'.pcap')
 capture_log=open(capture_path.with_suffix('.tcpdump.log'),'w')
 capture=subprocess.Popen(['tcpdump','-i',iface,'-nn','-s','128','-U','-w',str(capture_path),'ether src '+target_device['mac']+' and (arp or (udp and (host 192.168.254.254 or port 67 or port 68)))'],stdout=subprocess.DEVNULL,stderr=capture_log)
 print('CAPTURE',str(capture_path),flush=True)
 print('READY',args.device,'MODE',mode,'timeout',args.seconds,'control file single-use; target MAC',target_device['mac'],flush=True)
 end=time.monotonic()+args.seconds
 ready_at=time.time();active_state(False)
 # Announce only our temporary gateway address to the known pilot MAC.
 # No other host's IP is claimed. Stops with the bounded listener.
 mac=bytes.fromhex(open('/sys/class/net/'+iface+'/address').read().strip().replace(':',''))
 target=bytes.fromhex(target_device['mac'].replace(':',''))
 frame=target+mac+b'\x08\x06'+struct.pack('!HHBBH',1,0x0800,6,4,2)+mac+socket.inet_aton('192.168.1.1')+target+socket.inet_aton('192.168.1.108')
 raw_socket=socket.socket(socket.AF_PACKET,socket.SOCK_RAW,socket.htons(0x0806));raw_socket.bind((iface,0))
 last_arp=0;arp_count=0
 while time.monotonic()<end:
  if time.monotonic()-last_arp>=0.05:
   raw_socket.send(frame);last_arp=time.monotonic();arp_count+=1
  for s in select.select(sockets,[],[],0.05)[0]:
   data,peer=s.recvfrom(2048)
   print(json.dumps({'time':time.time(),'port':s.getsockname()[1],'peer':peer,'payload_hex':data.hex()}),flush=True)
   if s.getsockname()[1]==69 and data[:2]==b'\0\1':serve(data,peer)
finally:
 active_path.unlink(missing_ok=True)
 if capture:
  capture.send_signal(signal.SIGINT)
  try:capture.wait(timeout=5)
  except subprocess.TimeoutExpired:capture.kill();capture.wait()
 if capture_log:capture_log.close()
 print('COMPLETED',json.dumps(completed),flush=True)
 if raw_socket:raw_socket.close();print('ARP announcements',arp_count,flush=True)
 for s in sockets:s.close()
 for cleanup_args in reversed(added):
  r=subprocess.run(['ip']+cleanup_args,capture_output=True);print('CLEANUP',cleanup_args,'rc',r.returncode,flush=True)

if mode=='probe' and 'custom-kernel-x.cramfs.img' in completed and '.RAM_CHECK_OK' in completed and '.MUST_NOT_RUN' not in completed and 'failed.txt' in completed:
 proof.write_text(json.dumps({'device':target_device,'ram_check_ok':True,'abort_ok':True,'completed':completed,'time':time.time(),'manifest_sha256':manifest_sha},indent=2));print('TARGET RAM PROBE PASSED',args.device,flush=True)
(state/(args.device+'-'+mode+'-last.json')).write_text(json.dumps({'device':target_device,'mode':mode,'completed':completed,'time':time.time()},indent=2))

if mode=="probe":
 if not (".RAM_CHECK_OK" in completed and "failed.txt" in completed and ".MUST_NOT_RUN" not in completed):raise SystemExit("RAM probe NOT proven")
else:
 if not (".ALL_WRITES_RETURNED_OK" in completed and "success.txt" in completed and "failed.txt" not in completed):raise SystemExit("Flash incomplete: keep power on, inspect log; do not retry blindly")
