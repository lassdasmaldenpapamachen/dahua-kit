"""Authenticated VTH event connection. No credentials or raw RPC frames in logs."""
import asyncio
import contextlib
import hashlib
import json
import struct

class VTHEvents:
    def __init__(self, config, callback):
        self.config, self.callback = config, callback
        self.reader = self.writer = None
        self.session = self.sequence = 0
        self.object = None
        self.pending = {}
        self.read_task = None

    async def read(self):
        while True:
            raw = await self.reader.readexactly(32)
            header = struct.unpack('<8I',raw)
            total = header[6]
            if header[:2] != (32, 0x50494844) or not 0 < header[4] <= total <= 4_000_000:
                raise ValueError('Invalid frame')
            body = await self.reader.readexactly(header[4])
            while len(body) < total:
                part = struct.unpack('<8I',await self.reader.readexactly(32))
                if part[:4] != header[:4] or not 0 < part[4] <= total-len(body):
                    raise ValueError('Invalid fragment')
                body += await self.reader.readexactly(part[4])
            message = json.loads(body)
            if not isinstance(message,dict):raise ValueError('Invalid response')
            if message.get('method')=='client.notifyEventStream':
                events=message.get('params',{}).get('eventList',[])
                if not isinstance(events,list):raise ValueError('Invalid events')
                for event in events:
                    if isinstance(event,dict) and event.get('Code')=='JarvisManualMedia':
                        # Schedule in caller: do not block receive while an ACK waits on RPC.
                        self.callback(event)
            else:
                future=self.pending.get(message.get('id'))
                if future and not future.done():future.set_result(message)

    async def call(self, method, params=None, object_id=None):
        self.sequence+=1;seq=self.sequence
        msg=dict(method=method,params=params,id=seq,session=self.session)
        if object_id is not None:msg['object']=object_id
        future=asyncio.get_running_loop().create_future();self.pending[seq]=future
        body=json.dumps(msg,separators=(',',':')).encode()
        try:
            self.writer.write(struct.pack('<QLLQQ',0x5049484400000020,self.session,seq,len(body),len(body))+body)
            await self.writer.drain()
            return await asyncio.wait_for(future,8)
        finally:self.pending.pop(seq,None)

    async def connect(self):
        self.reader,self.writer=await asyncio.wait_for(asyncio.open_connection(self.config['host'],5000),5)
        self.read_task=asyncio.create_task(self.read())
        user=self.config['username']
        result=await self.call('global.login',dict(userName=user,password='',clientType='Web3.0',loginType='Direct'))
        self.session=result.get('session',0);challenge=result.get('params',{})
        if not challenge.get('realm') or not challenge.get('random'):raise ValueError('No login challenge')
        digest=hashlib.md5(f"{user}:{challenge['realm']}:{self.config['password']}".encode()).hexdigest().upper()
        digest=hashlib.md5(f"{user}:{challenge['random']}:{digest}".encode()).hexdigest().upper()
        result=await self.call('global.login',dict(userName=user,password=digest,clientType='Console',
            ipAddr=self.writer.get_extra_info('sockname')[0],loginType='Direct',passwordType='Default',authorityType='Default'))
        if result.get('result') is not True:raise PermissionError('VTH login failed')
        result=await self.call('eventManager.factory.instance');self.object=result.get('result')
        if type(self.object) is not int:raise ValueError('No event manager')
        result=await self.call('eventManager.attach',{'codes':['JarvisManualMedia']},self.object)
        if result.get('result') is not True:raise ValueError('Event subscription failed')

    async def notify(self, data):
        result=await self.call('eventManager.notify',dict(code='JarvisManualMediaResult',action='Start',index=0,param={},data=data),self.object)
        if result.get('result') is not True:raise ValueError('ACK rejected')

    async def heartbeat(self):
        while True:
            done,_=await asyncio.wait([self.read_task],timeout=20)
            if done:await self.read_task
            result=await self.call('global.keepAlive',{'timeout':60,'action':True})
            if result.get('result') is not True:raise ConnectionError('Heartbeat rejected')

    async def close(self):
        # Closing the authenticated session also removes its event subscriptions.
        if self.writer:
            self.writer.close()
            with contextlib.suppress(Exception):await self.writer.wait_closed()
        if self.read_task:
            self.read_task.cancel()
            await asyncio.gather(self.read_task,return_exceptions=True)
        for future in self.pending.values():
            if not future.done():future.cancel()

async def run_vth(history, device_id, config):
    """Keep one event connection per configured pilot. No gate or call commands."""
    while not history.stopping:
        client = None
        async def handle(event, connection):
            data=event.get('Data')
            if event.get('Action')!='Pulse' or type(event.get('Index')) is not int or event['Index']!=0 or not isinstance(data,dict):return
            if set(data)-{'Address','Action','Sequence','UTC','LocaleTime'}:return
            sequence=data.get('Sequence')
            if type(sequence) is not int or not 0 < sequence < 2**31:return
            try:
                await history.manual.request(device_id,data.get('Address'),data.get('Action'),sequence)
            except (TypeError,ValueError):
                with contextlib.suppress(Exception):
                    await connection.notify({'Sequence':sequence,'Status':'rejected'})
        def receive(event):
            history.spawn(handle(event, client))
        client=VTHEvents(config,receive)
        try:
            await client.connect()
            history.vth_clients[device_id]=client
            await client.heartbeat()
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            history.vth_errors[device_id]=type(exc).__name__
        finally:
            history.vth_clients.pop(device_id,None)
            await client.close()
        await asyncio.sleep(15)
