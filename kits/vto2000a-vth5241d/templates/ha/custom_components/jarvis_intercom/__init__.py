"""Private intercom history. No media or resident data in public entities."""
import asyncio
import contextlib
import logging
import re
import secrets
import shutil
import time
import uuid
from pathlib import Path
from aiohttp import web
import voluptuous as vol
import probatio
from homeassistant.helpers.http import KEY_HASS
from homeassistant.components import websocket_api
from homeassistant.components.http import HomeAssistantView
from homeassistant.components.camera import async_get_stream_source
from homeassistant.helpers.storage import Store
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from .policy import allowed_scope, visible, expiry, mark_seen
from .voicemail import read_pending, expire_spool
from .manual import ManualMedia
from .mobile_notify import notify_call
from .ringing import ringing_calls
from .vth_events import run_vth
from homeassistant.helpers.service import async_register_admin_service

DOMAIN = 'jarvis_intercom'
_LOGGER = logging.getLogger(__name__)
CONFIG_SCHEMA = vol.Schema({vol.Optional(DOMAIN): dict}, extra=vol.ALLOW_EXTRA)

class History:
    def __init__(self, hass, config):
        self.hass, self.config = hass, config
        self.rows = {}; self.lock = asyncio.Lock(); self.tasks = set(); self.recorders = {}
        self.store = Store(hass, 1, DOMAIN)
        self.media = Path(config['media_dir'])
        self.voicemail = Path('/config/.cache/jarvis-voicemail')
        self.notification_lock = asyncio.Lock()
        self.ami_connected = False
        self.stopping = False
        self.manual = ManualMedia(self)
        self.vth_clients = {}; self.vth_errors = {}

    def spawn(self, coroutine):
        task = self.hass.async_create_background_task(coroutine, DOMAIN)
        self.tasks.add(task); task.add_done_callback(self.tasks.discard)
        return task

    def authorized(self, user, scope):
        return bool(user and allowed_scope(user.id, scope, self.config['owner'], self.config['users']))

    async def save(self):
        await self.store.async_save({'rows': self.rows})

    async def begin(self, station, linkedid=None, caller=None, floors=None):
        async with self.lock:
            if linkedid:
                known = next((r for r in self.rows.values() if r.get('linkedid') == linkedid), None)
                if known:
                    # A physical ring can precede its correlated SIP identity.
                    if not known.get('caller') and caller: known['caller'] = caller
                    known['floors'] = sorted(set(known['floors']) | set(floors or []))
                    await self.save(); return known
            # Join a physical ring to its SIP leg, not unrelated internal calls.
            recent = next((r for r in reversed(list(self.rows.values())) if station and r['station'] == station and r['ended_at'] is None and time.time()-r['started_at'] < 20 and (not r.get('linkedid') or not linkedid)), None)
            if recent:
                if linkedid: recent['linkedid'] = linkedid
                if not recent.get('caller') and caller: recent['caller'] = caller
                recent['floors'] = sorted(set(recent['floors']) | set(floors or []))
                await self.save(); return recent
            now = time.time(); key = uuid.uuid4().hex
            row = dict(id=key, station=station, caller=caller, linkedid=linkedid, floors=sorted(set(floors or [])), started_at=now, answered_at=None, ended_at=None, seen={}, status='ringing', video='starting' if station else 'none')
            self.rows[key] = row; await self.save()
        if station: self.spawn(self.record(row))
        return row

    async def record(self, row):
        key = row['id']; temp = self.media / (key+'.partial.mp4')
        proc = None
        try:
            source = await async_get_stream_source(self.hass, self.config['stations'][row['station']]['camera'])
            binary = shutil.which('ffmpeg')
            if not source or not binary: raise RuntimeError('recorder_unavailable')
            args = [binary,'-hide_banner','-loglevel','error','-y']
            if source.startswith('rtsp:'): args += ['-rtsp_transport','tcp']
            args += ['-i',source,'-map','0:v:0','-map','0:a:0?','-c:v','copy','-c:a','aac','-b:a','64k','-ac','1','-ar','16000','-t','600','-movflags','+faststart',str(temp)]
            proc = await asyncio.create_subprocess_exec(*args,stdin=asyncio.subprocess.PIPE,stdout=asyncio.subprocess.DEVNULL,stderr=asyncio.subprocess.DEVNULL)
            self.recorders[key] = (proc, time.monotonic())
            async with self.lock: row['video']='recording'; await self.save()
            await asyncio.wait_for(proc.wait(), 620)
            good = proc.returncode == 0 and await self.hass.async_add_executor_job(lambda: temp.exists() and temp.stat().st_size > 1024)
            if good: await self.hass.async_add_executor_job(temp.replace,self.media/(key+'.mp4'))
            async with self.lock: row['video']='ready' if good else 'failed'; await self.save()
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            _LOGGER.warning('Recording unavailable (%s)',type(exc).__name__)
            async with self.lock: row['video']='failed'; await self.save()
        finally:
            self.recorders.pop(key,None)
            if proc and proc.returncode is None:
                proc.kill(); await proc.wait()
            await self.hass.async_add_executor_job(lambda: temp.unlink(missing_ok=True))

    async def finish(self, row, interrupted=False):
        async with self.lock:
            if row['ended_at'] is not None: return
            row['ended_at']=time.time()
            row['status']='answered' if row['answered_at'] else ('interrupted' if interrupted else 'missed')
            await self.save()
        self.spawn(self.stop_record(row['id']))
        self.spawn(notify_call(self, row, 'ended'))

    async def stop_record(self, key):
        await asyncio.sleep(10)
        recorder=self.recorders.get(key)
        if not recorder: return
        proc, started=recorder
        # Keep short calls for at least 20 seconds; longer calls retain the 10s tail.
        await asyncio.sleep(max(0, 20-(time.monotonic()-started)))
        if proc.returncode is None:
            with contextlib.suppress(BrokenPipeError,ConnectionResetError):
                proc.stdin.write(b'q\n'); await proc.stdin.drain()

    async def state_event(self, event):
        data=event.data; new=data.get('new_state'); old=data.get('old_state')
        if not new or new.state!='on' or (old and old.state=='on'): return
        for station,cfg in self.config['stations'].items():
            if data['entity_id']==cfg.get('doorbell'):
                await self.begin(station, floors=[])

    async def device_event(self, event):
        data=event.data
        if data.get('Code')=='JarvisManualMedia':
            payload=data.get('Data')
            if data.get('Action')!='Pulse' or type(data.get('Index')) is not int or data['Index']!=0 or not isinstance(payload,dict): return
            if set(payload)-{'Address','Action','Sequence','UTC','LocaleTime'}: return
            try:
                await self.manual.request(data.get('entity_id'),payload.get('Address'),payload.get('Action'),payload.get('Sequence'))
            except (ValueError,TypeError):
                _LOGGER.warning('Rejected manual capture event')
            return
        station=next((k for k,v in self.config['stations'].items() if v.get('sensor')==data.get('entity_id')),None)
        if not station: return
        payload=data.get('Data',{})
        if not isinstance(payload,dict): return
        code=data.get('Code')
        active=next((r for r in reversed(list(self.rows.values())) if r['station']==station and r['ended_at'] is None),None)
        if code=='CallNoAnswered' and active:
            floors=self.config['stations'][station].get('legacy_call_ids',{}).get(str(payload.get('CallID')),[])
            async with self.lock:
                active['floors']=sorted(set(active['floors'])|set(floors));await self.save()
        elif code=='VideoTalkLog' and active and not active.get('linkedid'):
            number=str(payload.get('LocalNumber',''))
            floor=self.config['endpoints'].get(number)
            async with self.lock:
                if floor: active['floors']=sorted(set(active['floors'])|{floor})
                try: seconds=float(payload.get('TalkTime',0))
                except (ValueError,TypeError): seconds=0
                if seconds>0:active['answered_at']=max(active['started_at'],time.time()-seconds)
                await self.save()
            await self.finish(active)

    def endpoint(self, channel):
        match=re.match(r'PJSIP/(.+)-[0-9a-fA-F]+$',channel or '')
        return match.group(1) if match else None

    async def ami_event(self, event):
        kind=event.get('Event'); linked=event.get('Linkedid')
        endpoint=self.endpoint(event.get('Channel'))
        dest=self.endpoint(event.get('DestChannel'))
        residents=self.config['endpoints']; stations=self.config['station_endpoints']
        floors=[residents[dest]] if dest in residents else []
        if endpoint in residents: floors=sorted(set(floors)|{residents[endpoint]})
        row=next((r for r in self.rows.values() if linked and r.get('linkedid')==linked),None)
        # PBX lifecycle events also cover SOS/house calls with no available target.
        # Scope comes from configured identities; never infer a floor from caller text.
        if kind=='UserEvent' and event.get('UserEvent')=='JarvisHouseCall':
            phase=event.get('Phase'); call_kind=event.get('Kind'); origin=event.get('Source')
            if not linked or call_kind not in ['room','house','sos'] or phase not in ['start','answered','end']:
                return
            if phase=='start':
                if not row and origin not in residents and origin not in stations: return
                event_floors=[residents[origin]] if origin in residents else []
                destination=event.get('Destination')
                if call_kind=='room' and destination in residents: event_floors.append(residents[destination])
                if call_kind in ('house','sos'): event_floors=sorted(set(residents.values()))
                row=await self.begin(row['station'] if row else stations.get(origin),linked,origin,event_floors)
                async with self.lock:
                    row['kind']=call_kind; row['destination']=destination
                    row['source_endpoint']=origin
                    await self.save()
                self.spawn(notify_call(self, row, 'ringing'))
            elif row and phase=='answered' and event.get('Endpoint') in residents:
                async with self.lock:
                    row['answered_at']=row['answered_at'] or time.time()
                    row['answered_by']=event['Endpoint'];row['status']='answered'
                    row['floors']=sorted(set(row['floors'])|{residents[event['Endpoint']]})
                    await self.save()
                self.spawn(notify_call(self, row, 'answered'))
            elif row and phase=='end':
                await self.finish(row)
            return
        if kind=='Newchannel' and endpoint in stations:
            row=await self.begin(stations[endpoint],linked,endpoint)
            row['source_uniqueid']=event.get('Uniqueid')
        elif kind=='DialBegin' and (endpoint in stations or endpoint in residents or row):
            row=await self.begin(stations.get(endpoint) if not row else row['station'],linked,event.get('CallerIDNum'),floors)
            if not row.get('source_uniqueid'): row['source_uniqueid']=event.get('Uniqueid')
        if not row: return
        if kind=='BridgeEnter' and endpoint in residents:
            async with self.lock:
                row['answered_at']=row['answered_at'] or time.time();row['answered_by']=endpoint;row['status']='answered';await self.save()
            self.spawn(notify_call(self, row, 'answered'))
        if kind=='Hangup' and event.get('Uniqueid')==row.get('source_uniqueid'):
            await self.finish(row)

    async def ami(self):
        while not self.stopping:
            writer=None
            try:
                reader,writer=await asyncio.open_connection(self.config.get('ami_host','127.0.0.1'),5038)
                writer.write(('Action: Login\r\nUsername: '+self.config['ami_user']+'\r\nSecret: '+self.config['ami_password']+'\r\nEvents: call,user\r\n\r\n').encode());await writer.drain()
                frame={}
                while not self.stopping:
                    try:
                        line=await asyncio.wait_for(reader.readline(),30)
                    except TimeoutError:
                        writer.write(b'Action: Ping\r\n\r\n'); await writer.drain(); continue
                    if not line: raise ConnectionError()
                    text=line.decode(errors='replace').strip()
                    if not text:
                        if frame.get('Response')=='Error': raise ConnectionError()
                        if frame.get('Response')=='Success': self.ami_connected=True
                        if frame.get('Event'): await self.ami_event(frame)
                        frame={}
                    elif ': ' in text:
                        k,v=text.split(': ',1);frame[k]=v
            except asyncio.CancelledError: raise
            except Exception:
                self.ami_connected=False
            finally:
                if writer: writer.close()
            await asyncio.sleep(5)

    async def import_voicemail(self):
        pending = await self.hass.async_add_executor_job(read_pending, self.voicemail)
        for msg in pending:
            async with self.lock:
                row=next((r for r in self.rows.values() if r.get('linkedid')==msg['linkedid']),None)
                if row is None:
                    key=uuid.uuid4().hex
                    row=dict(id=key,station=self.config['station_endpoints'][msg['source']],caller=msg['source'],linkedid=msg['linkedid'],floors=msg['floors'],started_at=msg['started'],answered_at=None,ended_at=msg['ended'],seen={},status='missed',video='none')
                    self.rows[key]=row
                # Do not relabel a real human answer as a missed call.
                if row.get('answered_at') is not None:
                    continue
                if row.get('voicemail_id')==msg['id'] and row.get('voicemail')=='ready':
                    continue
                row['floors']=sorted(set(row['floors'])|set(msg['floors']))
                row['ended_at']=row['ended_at'] or msg['ended']
                row['status']='missed'
                row['voicemail_id']=msg['id']
                row['voicemail_seconds']=msg['seconds']
                row['voicemail']='ready'
                await self.save()
            # Retain durable sidecar until media expiry so restart recovery is idempotent.

    async def cleanup(self):
        while not self.stopping:
            now=time.time()
            try:
                await self.import_voicemail()
                await self.hass.async_add_executor_job(expire_spool,self.voicemail)
            except OSError:
                _LOGGER.warning('Voicemail spool unavailable; retrying')
            for row in list(self.rows.values()):
                if row['ended_at'] is None and now-row['started_at']>600: await self.finish(row,True)
                deadline=expiry(row)
                if deadline and now>=deadline and row.get('voicemail')=='ready':
                    try:
                        vid=row['voicemail_id']
                        await self.hass.async_add_executor_job(lambda: [(self.voicemail/(vid+suffix)).unlink(missing_ok=True) for suffix in ['.wav','.json']])
                        async with self.lock: row['voicemail']='deleted';await self.save()
                    except OSError: _LOGGER.warning('Voicemail deletion will be retried')
                if deadline and now>=deadline and row['video'] not in ['deleted','none']:
                    try:
                        await self.hass.async_add_executor_job(lambda r=row: [(self.media/(r['id']+suffix)).unlink(missing_ok=True) for suffix in ['.mp4','.partial.mp4','.jpg','.partial.jpg']])
                        async with self.lock: row['video']='deleted';await self.save()
                    except OSError: _LOGGER.warning('Intercom media deletion will be retried')
            await asyncio.sleep(30)

    def listing(self, scope):
        now=time.time(); result=[]
        for row in sorted(self.rows.values(),key=lambda r:r['started_at'],reverse=True):
            if not visible(row,scope): continue
            item={k:v for k,v in row.items() if k not in ['linkedid','source_uniqueid','source_endpoint','seen','voicemail_id','capture_device']}
            item['expires_at']=expiry(row,None if scope=='all' else scope)
            item['seen']=bool(row['seen'].get(scope))
            if item['expires_at'] and now>=item['expires_at']:
                item['video']='deleted'
                if item.get('voicemail'):item['voicemail']='deleted'
            result.append(item)
        return {'calls':result[:200],'connected':self.ami_connected}

    async def stop(self,event):
        self.stopping=True
        for task in list(self.tasks):task.cancel()
        await asyncio.gather(*list(self.tasks),return_exceptions=True)

@websocket_api.websocket_command({probatio.Required('type'):DOMAIN+'/list',probatio.Required('scope'):probatio.In(['all','r1','r2','r3'])})
@websocket_api.async_response
async def ws_list(hass, connection, msg):
    h=hass.data[DOMAIN]
    if not h.authorized(connection.user,msg['scope']):connection.send_error(msg['id'],'unauthorized','Kein Zugriff');return
    connection.send_result(msg['id'],h.listing(msg['scope']))

@websocket_api.websocket_command({probatio.Required('type'):DOMAIN+'/ringing',probatio.Required('scope'):probatio.In(['all','r1','r2','r3'])})
@websocket_api.async_response
async def ws_ringing(hass, connection, msg):
    h=hass.data[DOMAIN]
    # Security: identical floor authorization to private call history; no channel names exposed.
    if not h.authorized(connection.user,msg['scope']):connection.send_error(msg['id'],'unauthorized','Kein Zugriff');return
    floor=h.config['users'].get(connection.user.id) if msg['scope']=='all' else msg['scope']
    connection.send_result(msg['id'],{'connected':h.ami_connected,'calls':ringing_calls(h.rows,floor,h.ami_connected),
        'stations':[s for s in h.config.get('sip_stations',['sw']) if s in ('sw','ne')]})

@websocket_api.websocket_command({probatio.Required('type'):DOMAIN+'/capture',probatio.Required('scope'):probatio.In(['all','r1','r2','r3']),probatio.Optional('station',default='sw'):probatio.In(['sw','ne']),probatio.Optional('action',default='status'):probatio.In(['status','snapshot','start','stop']),probatio.Optional('capture_id'):str})
@websocket_api.async_response
async def ws_capture(hass, connection, msg):
    h=hass.data[DOMAIN]
    # Security: floor and camera are server-owned. No client device, URL or path accepted.
    if not h.authorized(connection.user,msg['scope']):connection.send_error(msg['id'],'unauthorized','Kein Zugriff');return
    station=msg.get('station','sw')
    address=h.config['stations'].get(station,{}).get('capture_address')
    floor=h.config['users'].get(connection.user.id) if msg['scope']=='all' else msg['scope']
    if not address or floor not in ('r1','r2','r3'):
        connection.send_error(msg['id'],'capture_unavailable','Aufnahme für diesen Eingang nicht eingerichtet.');return
    device_id='web:'+connection.user.id
    action=msg.get('action','status')
    if action!='status':
        try:
            await h.manual.request(device_id,address,action,secrets.randbelow(2**31-1)+1,
                web_device={'floor':floor,'cameras':[address],'name':getattr(connection.user,'name',None)},capture_id=msg.get('capture_id'))
        except (ValueError,TypeError):
            connection.send_error(msg['id'],'capture_unavailable','Aufnahme derzeit nicht möglich. Bitte erneut versuchen.');return
    active=h.manual.active.get(device_id)
    busy_other=bool(active and active['address']!=address)
    if busy_other: active=None
    rows=[r for r in h.rows.values() if r.get('capture_device')==device_id and r.get('station')==station]
    latest=max(rows,key=lambda r:r['started_at']) if rows else None
    fields=['id','media_type','status','video','started_at','ended_at']
    connection.send_result(msg['id'],{'active':{k:active['row'].get(k) for k in fields} if active else None,
        'latest':{k:latest.get(k) for k in fields} if latest else None,'busy_other_station':busy_other})

@websocket_api.websocket_command({probatio.Required('type'):DOMAIN+'/seen',probatio.Required('scope'):probatio.In(['all','r1','r2','r3']),probatio.Required('call_id'):str})
@websocket_api.async_response
async def ws_seen(hass,connection,msg):
    h=hass.data[DOMAIN]
    if not h.authorized(connection.user,msg['scope']):connection.send_error(msg['id'],'unauthorized','Kein Zugriff');return
    async with h.lock:
        row=h.rows.get(msg['call_id'])
        if not row or not visible(row,msg['scope']):connection.send_error(msg['id'],'not_found','Nicht verfügbar');return
        if (row['video']=='ready' or row.get('voicemail')=='ready' or row.get('status')=='missed') and mark_seen(row,msg['scope'],time.time()):await h.save()
    connection.send_result(msg['id'],{})

class VideoView(HomeAssistantView):
    url='/api/jarvis_intercom/video/{scope}/{call_id}'
    name='api:jarvis_intercom:video'
    requires_auth=True
    async def get(self,request,scope,call_id):
        h=request.app[KEY_HASS].data[DOMAIN]
        if not h.authorized(request.get('hass_user'),scope):raise web.HTTPForbidden()
        row=h.rows.get(call_id)
        if not row or not visible(row,scope) or row['video']!='ready':raise web.HTTPNotFound()
        deadline=expiry(row,None if scope=='all' else scope)
        if deadline is None or time.time()>=deadline:raise web.HTTPGone()
        photo=row.get('media_type')=='photo'
        return web.FileResponse(h.media/(row['id']+('.jpg' if photo else '.mp4')),headers={'Cache-Control':'no-store','Content-Type':'image/jpeg' if photo else 'video/mp4'})

class VoicemailView(HomeAssistantView):
    url='/api/jarvis_intercom/voicemail/{scope}/{call_id}'
    name='api:jarvis_intercom:voicemail'
    requires_auth=True
    async def get(self,request,scope,call_id):
        h=request.app[KEY_HASS].data[DOMAIN]
        # Security review: use the same authenticated floor policy as private videos.
        if not h.authorized(request.get('hass_user'),scope):raise web.HTTPForbidden()
        row=h.rows.get(call_id)
        if not row or not visible(row,scope) or row.get('voicemail')!='ready':raise web.HTTPNotFound()
        deadline=expiry(row,None if scope=='all' else scope)
        if deadline is None or time.time()>=deadline:raise web.HTTPGone()
        ident=row.get('voicemail_id','')
        if not re.fullmatch(r'[0-9]{1,16}\.[0-9]{1,12}',ident):raise web.HTTPNotFound()
        return web.FileResponse(h.voicemail/(ident+'.wav'),headers={'Cache-Control':'no-store','Content-Type':'audio/wav'})

async def async_setup(hass, config):
    cfg=config[DOMAIN]
    for field in ['owner','users','stations','endpoints','station_endpoints','ami_user','ami_password','media_dir']:
        if field not in cfg: return False
    h=History(hass,cfg)
    await hass.async_add_executor_job(lambda:h.voicemail.mkdir(parents=True,exist_ok=True,mode=0o700))
    await hass.async_add_executor_job(lambda:h.media.mkdir(parents=True,exist_ok=True))
    saved=await h.store.async_load();h.rows=(saved or {}).get('rows',{})
    for row in h.rows.values():
        if row['ended_at'] is None:row['ended_at']=time.time();row['status']='interrupted'
        if row['video'] in ['recording','starting']:row['video']='failed'
    await hass.async_add_executor_job(lambda: [p.unlink(missing_ok=True) for pattern in ('*.partial.mp4','*.partial.jpg') for p in h.media.glob(pattern)])
    await h.save();hass.data[DOMAIN]=h
    hass.http.register_view(VideoView())
    hass.http.register_view(VoicemailView())
    websocket_api.async_register_command(hass,ws_capture);websocket_api.async_register_command(hass,ws_ringing);websocket_api.async_register_command(hass,ws_list);websocket_api.async_register_command(hass,ws_seen)
    hass.bus.async_listen('state_changed',h.state_event)
    hass.bus.async_listen('dahua_vto',h.device_event)
    hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP,h.stop)
    async def manual_capture(call):
        try:
            await h.manual.request(call.data['device'],call.data['address'],call.data['action'],call.data['sequence'])
        except (ValueError, TypeError) as exc:
            from homeassistant.exceptions import HomeAssistantError
            raise HomeAssistantError(str(exc)) from None
    async_register_admin_service(hass, DOMAIN, 'manual_capture', manual_capture,
        schema=vol.Schema({vol.Required('device'):str,vol.Required('address'):str,
            vol.Required('action'):vol.In(['snapshot','start','stop']),
            vol.Required('sequence'):vol.All(int,vol.Range(min=1,max=2**31-1))}))
    for device_id, device in cfg.get('manual_vths', {}).items():
        if device_id not in cfg.get('manual_devices', {}): return False
        h.spawn(run_vth(h, device_id, device))
    h.spawn(h.ami());h.spawn(h.cleanup())
    return True
