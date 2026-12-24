#!/usr/bin/env python3
"""Render profile-owned files offline; never overwrite a live HA installation."""
import argparse
import json
import os
import shutil
from pathlib import Path
from urllib.parse import quote
from profile import ROOT, load, render, save, require

def build(profile, output):
    p=load(profile);out=Path(output);out.mkdir(parents=True,exist_ok=True)
    os.umask(0o077)
    for source in (ROOT/'templates').rglob('*'):
        if not source.is_file() or source.relative_to(ROOT/'templates').parts[0]=='native':continue
        target=out/source.relative_to(ROOT/'templates');target.parent.mkdir(parents=True,exist_ok=True)
        if source.suffix in {'.py','.js','.json','.yaml','.conf'}:
            target.write_text(render(source.read_text(),p))
        else:shutil.copyfile(source,target)
        target.chmod(0o600)
    def write(path,text):
        f=out/path;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(text);f.chmod(0o600)
    def js(path,obj,prefix=''):
        write(path,prefix+json.dumps(obj,ensure_ascii=False,indent=2)+';\n')
    browser_path=out/'ha/jarvis-sip-pilot/browser-config.json'
    browser=json.loads(browser_path.read_text());browser['door_extensions']=[d['number'] for d in p['doors']]
    save(browser_path,browser)
    history=out/'ha/www/jarvis/jarvis-call-history.js'
    text=history.read_text().replace("timeZone:'Europe/Rome',",'')
    # Reuse the existing manual-media row/player paths in the standalone package.
    # The private dashboard had a separate media entry point; this small kit has one list.
    text=text.replace("const calls=this.rows.filter(r=>r.kind!=='manual');","const calls=this.rows;")
    text=text.replace('<h2>Anrufliste</h2>','<h2>Anrufe und Aufnahmen</h2>')
    text=text.replace('a.download=`Jarvis-${new Date(row.started_at*1000).toISOString().replace(/[:.]/g,\'-\')}.${row.media_type===\'photo\'?\'jpg\':\'mp4\'}`;',"a.download=`${row.id}.${row.media_type==='photo'?'jpg':'mp4'}`;")
    history.write_text(text)
    model={'owner':p['owner'],'people':[{'user':u['ha_id'],'floor':u['floor']} for u in p['users']],
           'floors':{r['key']:{'title':r['title']} for r in p['rooms']}}
    js('ha/www/jarvis/jarvis-model.js',model,'export const JARVIS_MODEL = ')
    write('ha/www/jarvis/intercom-card.js',"""import './jarvis-gates.js';
class IntercomCard extends HTMLElement {
 setConfig(config) {if(!this.view){this.view=document.createElement('jarvis-gates');this.append(this.view);}this.view.configure({site:'jarvis'});}
 set hass(value) {if(this.view)this.view.hass=value;}
 getCardSize() {return 12;}
}
if(!customElements.get('intercom-card'))customElements.define('intercom-card',IntercomCard);
""")
    cfg={'owner':p['owner'],'users':{u['ha_id']:u['floor'] for u in p['users']},'endpoints':{},
         'station_endpoints':{},'sip_stations':['sw','ne'],'stations':{},'ami_host':'127.0.0.1',
         'ami_user':'intercom','ami_password':p['credentials']['ami'],
         'media_dir':'/config/.cache/jarvis-intercom-media','manual_devices':{},'manual_cameras':{},
         'manual_vths':{},'mobile_notifications':{r['key']:[] for r in p['rooms']}}
    for u in p['users']:
        cfg['endpoints'][u['endpoint']]=u['floor'];cfg['endpoints'][u['endpoint']+'-in']=u['floor']
        if u['notify']:cfg['mobile_notifications'][u['floor']].append(u['notify'])
    for r in p['rooms']:
        cfg['endpoints'][r['number']]=r['key']
        identity='sensor.jarvis_vth_'+r['key']
        cfg['manual_devices'][identity]={'floor':r['key'],'cameras':[d['ip'] for d in p['doors']]}
        cfg['manual_vths'][identity]={'host':r['ip'],'username':'admin','password':p['credentials']['admin']}
    streams={}
    camera=p.get('camera',{})
    if camera.get('enabled'):
        cfg['manual_cameras'][camera['ip']]={'name':camera['name'],'stream':camera['rtsp']}
        for device in cfg['manual_devices'].values():device['cameras'].append(camera['ip'])
    for i,d in enumerate(p['doors']):
        stream=['gate_southwest','gate_northeast'][i]
        cfg['station_endpoints'][d['number']]=d['key']
        cfg['stations'][d['key']]={'capture_address':d['ip'],'camera':'camera.'+stream,
                                 'sensor':'sensor.'+stream,'doorbell':'binary_sensor.gate_'+d['key']+'_doorbell'}
        cfg['manual_cameras'][d['ip']]={'station':d['key'],'name':d['title'],'camera':'camera.'+stream}
        streams[stream]=['rtsp://admin:'+quote(p['credentials']['admin'],safe='')+'@'+d['ip']+':554/cam/realmonitor?channel=1&subtype=0']
    # JSON is a YAML subset. Keeping it as JSON avoids an extra YAML dependency in the builder.
    save(out/'ha/jarvis_intercom.yaml',cfg)
    save(out/'ha/go2rtc.yaml',{'streams':streams})
    save(out/'ha/intercom-dashboard.yaml',{'title':'Gegensprechanlage','views':[
        {'title':'Tore','path':'security-gates','cards':[{'type':'custom:intercom-card'}]},
        {'title':'Audiotest','path':'audio-test','icon':'mdi:microphone','cards':[
            {'type':'markdown','content':'Tippe auf **Echo testen**, erlaube das Mikrofon und sprich etwa 20 Sekunden. Deine Stimme soll zurückkommen. Tippe danach dieselbe Karte zum Auflegen an. Dieser Test ruft keine Außenstation an.'},
            {'type':'custom:sip-call-button','extension':'*990','name':'Echo testen','rainbow_border':False}]}]})
    write('ha/configuration.fragment.yaml',"""# Merge these top-level keys; never replace the whole configuration.yaml.
jarvis_intercom: !include jarvis_intercom.yaml
# If lovelace/dashboards already exists, merge only intercom-gates into it.
lovelace:
  dashboards:
    intercom-gates:
      mode: yaml
      title: Tore
      icon: mdi:doorbell-video
      show_in_sidebar: true
      filename: intercom-dashboard.yaml
""")
    # Link notifications to the supplied standalone dashboard, not a private dashboard route.
    notify=out/'ha/custom_components/jarvis_intercom/mobile_notify.py'
    notify.write_text(notify.read_text().replace("URL = '/jarvis/security-gates'","URL = '/intercom-gates/security-gates'"))
    native=[]
    for d in p['doors']+p['rooms']:
        n=d['number'];context='jarvis-door' if d in p['doors'] else 'jarvis-resident'
        # Source IP restriction is a second bound in addition to digest authentication.
        permits='\n'.join('permit='+ip+'/32' for ip in [d['ip'],d.get('wifi_ip')] if ip)
        native.append(f'''[{n}]
type=endpoint
transport=transport-udp
context={context}
disallow=all
allow=alaw,ulaw,h264
direct_media=no
dtmf_mode=auto_info
allow_transfer=no
callerid="{d['title']}" <{n}>
auth=auth{n}
aors={n}
deny=0.0.0.0/0
{permits}

[{n}]
type=aor
max_contacts=1
remove_existing=yes
qualify_frequency=60

[auth{n}]
type=auth
auth_type=userpass
realm=VDP
username={n}
password={p['credentials']['sip']}
''')
    write('pbx/pjsip_custom.conf','\n'.join(native))
    write('pbx/pjsip.conf',f'''[global]
type=global
use_callerid_contact=yes
user_agent=Intercom-PBX
[transport-udp]
type=transport
protocol=udp
bind={p['network']['ha_ip']}:5060
#include pjsip_custom.conf
#include pjsip-jarvis-browser.conf
''')
    write('pbx/extensions.conf','[general]\nstatic=yes\nwriteprotect=yes\n[default]\nexten => _X!,1,Hangup(21)\n#include extensions-jarvis-house.conf\n')
    write('pbx/http.conf','[general]\nenabled=yes\nbindaddr=172.30.32.1\nbindport=8088\ntlsenable=no\nenablestatic=no\n')
    write('pbx/rtp.conf','[general]\nrtpstart=10000\nrtpend=10199\nicesupport=yes\n')
    write('pbx/manager.conf',f'''[general]
enabled=yes
port=5038
bindaddr=127.0.0.1
[intercom]
secret={p['credentials']['ami']}
deny=0.0.0.0/0
permit=127.0.0.1/32
read=call,user,reporting
write=none
''')
    write('pbx/modules.conf','[modules]\nautoload=yes\nnoload=chan_iax2.so\nnoload=pbx_dundi.so\nnoload=chan_skinny.so\nnoload=chan_mgcp.so\nnoload=chan_unistim.so\nnoload=chan_ooh323.so\nnoload=res_config_ldap.so\nnoload=res_phoneprov.so\n')
    write('nginx/nginx_proxy_default_intercom.conf','''location = /sip/ws {
    proxy_pass http://172.30.32.1:8088/ws;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "upgrade";
    proxy_set_header Host $host;
    proxy_read_timeout 3600s;
    proxy_send_timeout 3600s;
}
''')
    save(out/'nginx/options.json',{'domain':p['network']['domain'],'certfile':'fullchain.pem','keyfile':'privkey.pem','hsts':'',
        'customize':{'active':True,'default':'nginx_proxy_default*.conf','servers':'nginx_proxy/*.conf'},'cloudflare':False,'real_ip_from':[]})
    save(out/'tailscale/grants.fragment.json',{'grants':[{'src':['group:intercom'],'dst':[p['network']['tailnet_ip']],
          'ip':['tcp:443','udp:10000-10199']}]})
    audio=out/'ha/.cache/jarvis-voicemail/prompts';audio.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(ROOT/'assets/pbx/msg_tip.wav',audio/'msg_tip.wav')
    save(out/'render-report.json',{'schema_version':1,'profile':str(Path(profile).name),'users':5,'rooms':3,'doors':2,
         'status':'OFFLINE_RENDERED','live_changes':False,'required_manual_bindings':['HA UUIDs','device administrator credentials','camera entities','optional gate relay scripts','TLS/DNS/Tailscale membership']})
    print('Rendered:',out,'— no live changes.')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('profile');parser.add_argument('--output',default='build/config')
    args=parser.parse_args();build(args.profile,args.output)
