#!/usr/bin/env python3
"""Bounded native RPC: inventory, backup, reviewed plan, apply and selective restore."""
import argparse
import copy
import hashlib
import json
import socket
import struct
import time
import urllib.request
from pathlib import Path
from profile import ROOT, load, require, save

class RPC:
    def __init__(self, host, family, username, password, legacy=False):
        self.family=family;self.host=host;self.seq=0;self.session=0;self.sock=None
        if family=='vth':
            self.sock=socket.create_connection((host,5000),timeout=5);self.sock.settimeout(8)
        params={'userName':username,'password':'','clientType':'Web3.0','loginType':'Direct'}
        if legacy:
            require(family=='vth','Legacy login variant only established for VTH')
            params={'clientType':'','ipAddr':'(null)','loginType':'Direct'}
        try:
            response=self.call('global.login',params,login=True)
            self.session=response.get('session',0);c=response.get('params',{})
            require(bool(c.get('realm') and c.get('random')),'Missing login challenge')
            digest=hashlib.md5(f"{username}:{c['realm']}:{password}".encode()).hexdigest().upper()
            params['password']=hashlib.md5(f"{username}:{c['random']}:{digest}".encode()).hexdigest().upper()
            params['userName']=username
            if family=='vth' and not legacy:params.update(clientType='Console',ipAddr=self.sock.getsockname()[0],passwordType='Default',authorityType='Default')
            require(self.call('global.login',params,login=True).get('result') is True,'Credential rejected. Stop; no password guessing.')
        except Exception:
            if self.sock:self.sock.close()
            raise

    def read(self, length):
        result=b''
        while len(result)<length:
            chunk=self.sock.recv(length-len(result))
            if not chunk:raise EOFError('DHIP closed')
            result+=chunk
        return result

    def call(self, method, params=None, obj=None, login=False):
        self.seq+=1
        msg={'method':method,'params':params,'id':self.seq,'session':self.session}
        if obj is not None:msg['object']=obj
        body=json.dumps(msg,separators=(',',':')).encode()
        if self.family=='vto':
            req=urllib.request.Request('http://'+self.host+('/RPC2_Login' if login else '/RPC2'),data=body,headers={'Content-Type':'application/json'})
            with urllib.request.urlopen(req,timeout=8) as response:
                raw=response.read(4_000_001)
            require(len(raw)<=4_000_000,'Oversized RPC response')
            result=json.loads(raw);require(isinstance(result,dict),'Invalid RPC response');return result
        self.sock.sendall(struct.pack('<QLLQQ',0x5049484400000020,self.session,self.seq,len(body),len(body))+body)
        # TODO(review): physical validation remains required for every vendor firmware revision.
        for _ in range(100):
            h=struct.unpack('<8I',self.read(32));total=h[6]
            require(h[:2]==(32,0x50494844) and 0<h[4]<=total<=4_000_000,'Invalid DHIP frame')
            data=self.read(h[4])
            while len(data)<total:
                part=struct.unpack('<8I',self.read(32))
                require(part[:4]==h[:4] and 0<part[4]<=total-len(data),'Invalid DHIP fragment')
                data+=self.read(part[4])
            result=json.loads(data);require(isinstance(result,dict),'Invalid RPC response')
            if result.get('id')==self.seq:return result
        raise RuntimeError('No matching RPC reply')

    def checked(self,method,params=None,obj=None):
        result=self.call(method,params,obj)
        require(bool(result.get('result')),'RPC failed: '+method+' code '+str(result.get('error',{}).get('code')))
        return result

    def table(self,name):return self.checked('configManager.getConfig',{'name':name})['params']['table']

    def set_table(self,name,table):
        self.checked('configManager.setConfig',{'name':name,'table':table})
        require(self.table(name)==table,'Readback mismatch: '+name)

    def contacts(self):
        if self.family!='vth':return []
        obj=self.checked('RecordFinder.factory.create',{'name':'VideoTalkContact'})['result']
        require(type(obj) is int,'Invalid RecordFinder handle')
        try:
            self.checked('RecordFinder.startFind',{'condition':{}},obj)
            rows=self.checked('RecordFinder.doFind',{'count':100},obj)['params']['records']
            require(isinstance(rows,list) and len(rows)<100,'Contact list incomplete')
            return sorted(rows,key=lambda r:r['RecNo'])
        finally:
            self.call('RecordFinder.stopFind',None,obj);self.call('RecordFinder.destroy',None,obj)

    def close(self):
        try:self.call('global.logout')
        finally:
            if self.sock:self.sock.close()

def identity(rpc, require_sip=True):
    info=rpc.checked('magicBox.getSystemInfo')['params'];net=rpc.table('Network')
    expected=('VTH5241D','1.10','4.300.0000000.5.R') if rpc.family=='vth' else ('VTO2000A','1.00','4.300.0000002.0.R')
    version=rpc.checked('magicBox.getSoftwareVersion')['params']['version']['Version']
    require((info['deviceType'],info['hardwareVersion'])==expected[:2] and info['processor']=='dm365','Unsupported hardware')
    if require_sip:require(version==expected[2],'First install the specified original SIP firmware; do not write this config to legacy firmware')
    return {'model':info['deviceType'],'hardware':info['hardwareVersion'],'processor':info['processor'],'version':version,
            'mac':net['eth0']['PhysicalAddress'].lower(),'serial_hash':hashlib.sha256(info['serialNumber'].encode()).hexdigest()[:12]}

def find_device(p,key):
    rows=[('vth',d) for d in p['rooms']]+[('vto',d) for d in p['doors']]
    require(len([d for _,d in rows if d['key']==key])==1,'Unknown device key')
    return next((family,d) for family,d in rows if d['key']==key)

def desired_tables(p,d,family,before):
    after={}
    def edit(key):
        require(key in before,'Missing config table '+key)
        after[key]=copy.deepcopy(before[key]);return after[key]
    edit('General')['MachineName']=d['title']
    sip=edit('SIP');number=d['number'];host=p['network']['ha_ip']
    sip.update(AuthID=number,UserID=number,AuthPassword=p['credentials']['sip'],UserEnable=True,
               SIPServer=host,SIPServerPort=5060,OutboundProxy=host,OutboundProxyPort=5060,RegisterRealm='VDP',RouteEnable=False)
    if 'Enable' in sip:sip['Enable']=True
    if 'Proxy' in sip:sip['Proxy']=host
    if 'RegExpiration' in sip:sip['RegExpiration']=60
    if family=='vth':
        sip['NotifyID']=number
        num=edit('VTHNumberInfo');old=num['ShortNumber']
        require(bool(old),'Missing old short number')
        for k in ['MiddleNumber','VirtualNumber']:
            require(num[k].endswith(old),'Unexpected long-number layout')
            num[k]=num[k][:-len(old)]+number
        num.update(ShortNumber=number,SubNumber='0',Type='Main')
        vtos=edit('VTOInfo')
        for i,door in enumerate(p['doors']):
            key=f'Vto{i:02d}';require(key in vtos,'Missing VTO slot')
            vtos[key].update(Address=door['ip'],Enable=True,MachineAddress=door['title'],MiddleNumber=door['number'],Username='admin',Password=p['credentials']['admin'],Port=5000,LockNumber=2)
        if 'SyncVTOTime' in before:edit('SyncVTOTime')['SyncEnable']=False
        camera=p.get('camera',{})
        if camera.get('enabled'):
            ipc=edit('VTHRemoteIPCInfo')
            require('Ipc00' in ipc,'No camera slot Ipc00')
            require(ipc['Ipc00']['Address'] in ('0.0.0.0','',camera['ip']),'Ipc00 already assigned; review before replacing')
            ipc['Ipc00'].update(Address=camera['ip'],Channel=0,IpcRely='IPC',MachineAddress=camera['name'],
                 Password=camera['password'],Port=554,ProtocolType='Onvif',StreamType='Extra1',UserName=camera['username'])
    else:
        sip.update(SIPServerLoginUserName=number,SIPServerLoginPWD=p['credentials']['sip'],IsMainVTO=0)
        edit('VTOCall').update(VTOShortNumber=number,VillaCallVTHNum=p['rooms'][0]['number'],MiddleNumberCallEnable=False)
        edit('VTOBasicInfo')['Number']=number
        layout=edit('VTOModuleLayout')
        require(isinstance(layout,list) and isinstance(layout[0],list) and len(layout[0])==3 and len(layout[0][0])==1 and len(layout[0][1])==3,'Different button module layout; map it manually before continuing')
        layout[0][0]=[p['rooms'][2]['number']]
        layout[0][1]=[p['rooms'][1]['number'],p['rooms'][0]['number'],p['house_number']]
    media=json.loads((ROOT/'templates/native'/f'{family}-media.json').read_text())
    for k,v in media.items():
        require(k in before,'Missing media table '+k);after[k]=v
    ntp=edit('NTP');ntp.update(Address=p['network']['gateway'],Enable=True,Port=123)
    if family=='vth' and p['wifi']['ssid'] and d.get('wifi_ip'):
        wlan=edit('WLan');network=edit('Network')
        require('eth2' in wlan and 'eth2' in network,'No supported WLAN interface eth2')
        require(network['DefaultInterface']=='eth0','Keep LAN connected and primary while preparing Wi-Fi')
        w=wlan['eth2'];require(isinstance(w['Keys'],list) and len(w['Keys'])>=1,'Unsupported WLAN key table')
        w.update(Authentication='WPA/WPA2',DataEncryption='AES',Encryption='WPA2-PSK-AES',KeyFlag=True,KeyID=0,KeyType='Hex',
                 Enable=True,ConnectEnable=True,LinkEnable=True,BSSID='',SSID=p['wifi']['ssid'])
        w['Keys'][0]=p['wifi']['password']
        net={'IPAddress':d['wifi_ip'],'SubnetMask':'255.255.255.0','DefaultGateway':p['network']['gateway'],
             'DnsServers':[p['network']['gateway'],p['network']['gateway']],'DhcpEnable':True}
        w['Network'].update(net);network['eth2'].update(net)
        # Network changes are last; firmware may normalize DNS mirror fields on readback.
        after['Network']=after.pop('Network')
    return {k:v for k,v in after.items() if v!=before[k]}

def contact_records(p):
    template=json.loads((ROOT/'templates/native/contact.json').read_text())
    result=[]
    for label,number in [(r['contact'],r['number']) for r in p['rooms']]+[('Hausanruf',p['house_number'])]:
        row=copy.deepcopy(template);row['FirstName']=label;row['VTShortNumber']=number;result.append(row)
    return result

def run(args):
    p=load(args.profile);family,d=find_device(p,args.device)
    if args.action=='plan':
        snapshot=json.loads(Path(args.backup).read_text());require(snapshot['device']==d['key'],'Wrong device backup')
        require(snapshot['identity']['mac']==d['mac'] and snapshot['identity']['serial_hash']==d['serial_hash'],'Put read-only inventory identity into the profile before planning')
        after=desired_tables(p,d,family,snapshot['config'])
        plan={'device':d['key'],'family':family,'identity':snapshot['identity'],'host':d['ip'],
              'before':{k:snapshot['config'][k] for k in after},'after':after,
              'contacts_before':snapshot['contacts'],'contacts_after':contact_records(p) if family=='vth' else []}
        require(len(plan['contacts_before'])<=4,'Extra contacts exist; do not overwrite without a separate plan')
        save(args.output,plan);print('Plan saved. Changed tables:',', '.join(after));return
    access=json.loads(Path(args.access).read_text()) if args.access else {'username':'admin','password':p['credentials']['admin']}
    require(not args.legacy_login or args.action=='backup','Legacy login is read-only')
    rpc=RPC(d['ip'],family,access['username'],access['password'],args.legacy_login)
    try:
        ident=identity(rpc,require_sip=args.action!='backup')
        if args.action=='backup':
            save(args.output,{'device':d['key'],'family':family,'identity':ident,'time':time.time(),'config':rpc.table('All'),'contacts':rpc.contacts()})
            print(json.dumps({'identity':ident,'backup':args.output}));return
        plan=json.loads(Path(args.plan).read_text())
        require(plan['device']==d['key'] and plan['host']==d['ip'] and ident==plan['identity'],'Plan/identity mismatch')
        require(d['mac']==ident['mac'] and d['serial_hash']==ident['serial_hash'],'Profile identity mismatch')
        wanted=plan['after'] if args.action=='apply' else plan['before']
        old=plan['before'] if args.action=='apply' else plan['after']
        # Auth/config review: all preconditions checked before the first write.
        for k in wanted:
            current=rpc.table(k)
            require(current==old[k] or (args.action=='restore-tables' and current==wanted[k]),'Drift in '+k+'; take a new backup and review')
        require(rpc.contacts()==plan['contacts_before'] if args.action=='apply' else True,'Contacts changed since plan')
        journal={'device':d['key'],'action':args.action,'written':[],'started':time.time()};save(args.output,journal)
        for k,v in wanted.items():
            rpc.set_table(k,v);journal['written'].append(k);save(args.output,journal)
        if family=='vth' and args.action=='apply':
            existing=rpc.contacts();obj=rpc.checked('RecordUpdater.factory.instance',{'name':'VideoTalkContact'})['result']
            try:
                for i,row in enumerate(plan['contacts_after']):
                    if i<len(existing):rpc.checked('RecordUpdater.update',{'recno':existing[i]['RecNo'],'record':row},obj)
                    else:rpc.checked('RecordUpdater.insert',{'record':row},obj)
                    require([{k:v for k,v in r.items() if k!='RecNo'} for r in rpc.contacts()][:i+1]==plan['contacts_after'][:i+1],'Contact readback mismatch')
            finally:rpc.call('RecordUpdater.destroy',None,obj)
        journal['completed']=time.time();journal['contacts_restored']=False;save(args.output,journal)
        print('Configuration readback passed. Contacts require separate review on restore; network was not changed.')
    finally:rpc.close()

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=['backup','plan','apply','restore-tables'])
    parser.add_argument('profile');parser.add_argument('device',choices=['sw','ne','r1','r2','r3']);parser.add_argument('--backup');parser.add_argument('--plan');parser.add_argument('--output',required=True)
    parser.add_argument('--access',help='Private JSON with username/password; credentials never appear in command arguments')
    parser.add_argument('--legacy-login',action='store_true',help='Read-only VTH 3.200 login variant')
    args=parser.parse_args()
    if args.action=='plan':parser.error('--backup required') if not args.backup else None
    if args.action in ('apply','restore-tables'):parser.error('--plan required') if not args.plan else None
    run(args)
