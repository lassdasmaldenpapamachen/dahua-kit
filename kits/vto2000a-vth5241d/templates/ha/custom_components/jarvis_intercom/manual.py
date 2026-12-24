"""Central, bounded capture from configured streams; VTH supplies no URLs or paths."""
import asyncio
import contextlib
import re
import shutil
import time
import unicodedata
import uuid
from pathlib import Path
from homeassistant.components.camera import async_get_stream_source

class ManualMedia:
    def __init__(self, history):
        self.h = history
        self.active = {}
        self.recent = {}
        self.last = {}
        self.lock = asyncio.Lock()

    async def request(self, device_id, address, action, sequence, *, web_device=None, capture_id=None):
        devices = self.h.config.get('manual_devices', {})
        cameras = self.h.config.get('manual_cameras', {})
        # web_device is derived by the authenticated WS handler, never supplied by a client.
        device = web_device if web_device is not None else devices.get(device_id)
        if not device or device.get('floor') not in ('r1','r2','r3'):
            raise ValueError('Unknown device')
        if address not in cameras or address not in device.get('cameras', []):
            raise ValueError('Camera not allowed')
        if action not in ('snapshot','start','stop') or type(sequence) is not int or not 0 < sequence < 2**31:
            raise ValueError('Invalid capture action')
        async with self.lock:
            now = time.monotonic()
            self.recent = {k:v for k,v in self.recent.items() if now-v[0] < 600}
            key = (device_id, sequence)
            if key in self.recent:
                previous = self.recent[key]
                if previous[1:3] != (address, action):
                    raise ValueError('Conflicting request')
                return previous[3]
            active = self.active.get(device_id)
            if action == 'stop':
                if not active or active['address'] != address:
                    raise ValueError('No matching recording')
                if web_device is not None and (active['row']['id'] != capture_id or active['row']['media_type'] != 'video'):
                    raise ValueError('Recording changed')
                active['stop'].set()
                result = active['row']['id']
            else:
                if active or now-self.last.get(device_id, -100) < 2 or len(self.active) >= 3:
                    raise ValueError('Capture busy')
                if await self.h.hass.async_add_executor_job(lambda: shutil.disk_usage(self.h.media).free) < 1024**3:
                    raise ValueError('Insufficient storage')
                ident = uuid.uuid4().hex
                if web_device is not None:
                    # Trusted HA display name only; filenames never contain client paths.
                    name = unicodedata.normalize('NFKD', web_device.get('name') or 'benutzer').encode('ascii','ignore').decode().lower()
                    name = re.sub(r'[^a-z0-9]+','-',name).strip('-')[:40].rstrip('-') or 'benutzer'
                    ident = 'mobile_'+name+'_'+ident
                row = dict(id=ident, kind='manual', station=cameras[address].get('station'),
                           caller=None, floors=[device['floor']], started_at=time.time(),
                           answered_at=None, ended_at=None, seen={}, status='capturing',
                           video='starting', media_type='photo' if action=='snapshot' else 'video',
                           camera_name=cameras[address]['name'])
                row['capture_device'] = device_id
                row['capture_source'] = 'app' if web_device is not None else 'device'
                item = dict(row=row, address=address, sequence=sequence, stop=asyncio.Event())
                async with self.h.lock:
                    self.h.rows[row['id']] = row
                    await self.h.save()
                self.active[device_id] = item
                self.last[device_id] = now
                self.h.spawn(self.capture(device_id, item, cameras[address]))
                result = row['id']
            self.recent[key] = (now, address, action, result)
            # Limit memory even when a device sends many unique stop requests.
            while len(self.recent) > 128:
                self.recent.pop(next(iter(self.recent)))
            return result

    async def capture(self, device_id, item, camera):
        row = item['row']; photo = row['media_type']=='photo'
        suffix = '.jpg' if photo else '.mp4'
        temp = self.h.media/(row['id']+'.partial'+suffix)
        final = self.h.media/(row['id']+suffix)
        proc = waiter = stopper = None
        good = False
        try:
            source = camera.get('stream')
            if not source:
                source = await async_get_stream_source(self.h.hass, camera['camera'])
            binary = shutil.which('ffmpeg')
            if not binary or not source:
                raise RuntimeError('Recorder unavailable')
            args = [binary,'-hide_banner','-loglevel','error','-y']
            if source.startswith('rtsp:'): args += ['-rtsp_transport','tcp']
            args += ['-i',source,'-map','0:v:0']
            if photo:
                args += ['-frames:v','1','-q:v','3','-update','1',str(temp)]
            else:
                args += ['-map','0:a:0?','-c:v','copy','-c:a','aac','-b:a','64k',
                         '-ac','1','-ar','16000','-t','300','-fs','268435456',
                         '-movflags','+faststart',str(temp)]
            proc = await asyncio.create_subprocess_exec(*args, stdin=asyncio.subprocess.PIPE,
                    stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
            async with self.h.lock:
                row['video']='recording'; await self.h.save()
            await self.reply(device_id, item, 'recording')
            waiter = asyncio.create_task(proc.wait())
            stopper = asyncio.create_task(item['stop'].wait())
            done, _ = await asyncio.wait([waiter,stopper], timeout=20 if photo else 310,
                                         return_when=asyncio.FIRST_COMPLETED)
            if waiter not in done:
                # Stop and timeouts must close MP4 cleanly before exposing a file.
                with contextlib.suppress(BrokenPipeError,ConnectionResetError):
                    proc.stdin.write(b'q\n'); await proc.stdin.drain()
                await asyncio.wait_for(asyncio.shield(waiter), 10)
            good = proc.returncode == 0 and await self.h.hass.async_add_executor_job(
                lambda: temp.is_file() and temp.stat().st_size > 128)
            if good:
                await self.h.hass.async_add_executor_job(temp.replace, final)
        except asyncio.CancelledError:
            raise
        except Exception:
            # Never log RTSP URLs: they may contain credentials.
            good = False
        finally:
            for task in (waiter,stopper):
                if task and not task.done(): task.cancel()
            if proc and proc.returncode is None:
                proc.kill(); await proc.wait()
            await asyncio.gather(*(t for t in (waiter,stopper) if t), return_exceptions=True)
            await self.h.hass.async_add_executor_job(lambda: temp.unlink(missing_ok=True))
            async with self.h.lock:
                row['ended_at']=time.time()
                row['video']='ready' if good else 'failed'
                row['status']='saved' if good else 'failed'
                await self.h.save()
            self.active.pop(device_id,None)
            await self.reply(device_id, item, row['status'])
            self.h.hass.bus.async_fire('jarvis_manual_media_result',
                {'device':device_id,'capture_id':row['id'],'status':row['status']})

    async def reply(self, device_id, item, status):
        client = getattr(self.h, 'vth_clients', {}).get(device_id)
        if client:
            with contextlib.suppress(Exception):
                await client.notify({'Sequence':item['sequence'],'Status':status,
                                     'Address':item['address']})
