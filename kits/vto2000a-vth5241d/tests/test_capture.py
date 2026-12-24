"""Exercise the actual scoped handler and shared recorder request lifecycle."""
import ast
import asyncio
import contextlib
import importlib.util
import re
import secrets
import shutil
import tempfile
import time
import unittest
import uuid
import unicodedata
from pathlib import Path
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[1]/'templates/ha/custom_components/jarvis_intercom'
spec=importlib.util.spec_from_file_location('policy',ROOT/'policy.py')
policy=importlib.util.module_from_spec(spec);spec.loader.exec_module(policy)
scope={'asyncio':asyncio,'time':time,'uuid':uuid,'shutil':shutil,'DOMAIN':'jarvis_intercom','secrets':secrets,'re':re,'unicodedata':unicodedata}
for path,name in [(ROOT/'manual.py','ManualMedia'),(ROOT/'__init__.py','ws_capture')]:
    node=next(n for n in ast.parse(path.read_text()).body if getattr(n,'name',None)==name)
    node.decorator_list=[]
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),'exec'),scope)

class Capture(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        async def executor(fn):return fn()
        async def save():pass
        self.h=SimpleNamespace(config={'users':{'owner':'r1','one':'r1','two':'r2','three':'r3'},'stations':{'sw':{'capture_address':'192.168.50.70'},'ne':{'capture_address':'192.168.50.71'}},'manual_devices':{'vth':{'floor':'r1','cameras':['192.168.50.70']}},'manual_cameras':{'192.168.50.70':{'name':'Eingang 1','station':'sw'},'192.168.50.71':{'name':'Eingang 2','station':'ne'}}},rows={},media=Path(self.tmp.name),lock=asyncio.Lock(),save=save,spawn=lambda coro:coro.close(),hass=SimpleNamespace(async_add_executor_job=executor),authorized=lambda user,sc:bool(user and policy.allowed_scope(user.id,sc,'owner',{'one':'r1','two':'r2','three':'r3'})))
        self.h.manual=scope['ManualMedia'](self.h)
        self.hass=SimpleNamespace(data={'jarvis_intercom':self.h})

    async def asyncTearDown(self):self.tmp.cleanup()

    async def request(self,user,sc='r1',action='status',**kw):
        replies=[]
        c=SimpleNamespace(user=SimpleNamespace(id=user,name='Älex ../ Test') if user else None,send_error=lambda *a:replies.append(('error',a)),send_result=lambda *a:replies.append(('ok',a[-1])))
        await scope['ws_capture'](self.hass,c,dict(id=1,scope=sc,action=action,**kw))
        return replies[-1]

    async def test_authorization_and_private_status(self):
        for user,sc in [(None,'r1'),('two','r1'),('one','all'),('one','r2')]:
            self.assertEqual((await self.request(user,sc,'start'))[0],'error')
        self.assertEqual(len(self.h.rows),0)
        result=await self.request('owner','all','snapshot')
        self.assertEqual(result[0],'ok')
        self.assertEqual(result[1]['active']['media_type'],'photo')
        self.assertIsNone((await self.request('one'))[1]['active'])
        self.assertIsNone((await self.request('one'))[1]['latest'])

    async def test_exact_recording_and_separate_vth(self):
        vth=await self.h.manual.request('vth','192.168.50.70','start',1)
        result=await self.request('one',action='start');ident=result[1]['active']['id']
        self.assertNotEqual(ident,vth)
        self.assertRegex(ident,r'^mobile_alex-test_[a-f0-9]{32}$')
        self.assertRegex(vth,r'^[a-f0-9]{32}$')
        self.assertEqual((await self.request('one',action='start'))[0],'error')
        self.assertEqual((await self.request('one',action='stop',capture_id=vth))[0],'error')
        self.assertFalse(self.h.manual.active['vth']['stop'].is_set())
        self.assertFalse(self.h.manual.active['web:one']['stop'].is_set())
        self.assertEqual((await self.request('one',action='stop',capture_id=ident))[0],'ok')
        self.assertTrue(self.h.manual.active['web:one']['stop'].is_set())
        self.assertFalse(self.h.manual.active['vth']['stop'].is_set())
        row=self.h.rows[ident];row.update(status='saved',video='ready',ended_at=time.time())
        self.h.manual.active.pop('web:one')
        status=(await self.request('one'))[1]
        self.assertIsNone(status['active']);self.assertEqual(status['latest']['status'],'saved')
        self.assertEqual(row['capture_source'],'app');self.assertEqual(self.h.rows[vth]['capture_source'],'device')

    async def test_capture_limit_and_no_photo_stop(self):
        photo=(await self.request('one',action='snapshot'))[1]['active']['id']
        self.assertEqual((await self.request('one',action='stop',capture_id=photo))[0],'error')
        self.assertEqual((await self.request('one',action='snapshot'))[0],'error')
        self.assertEqual(len(self.h.rows),1)

    async def test_both_entrances_all_floors(self):
        for user,floor in [('one','r1'),('two','r2'),('three','r3')]:
            for station in ('sw','ne'):
                self.h.manual.active.clear();self.h.manual.last.clear()
                result=await self.request(user,floor,'snapshot',station=station)
                self.assertEqual(result[0],'ok')
                row=self.h.rows[result[1]['active']['id']]
                self.assertEqual(row['floors'],[floor]);self.assertEqual(row['station'],station)

    async def test_other_entrance_cannot_stop_recording(self):
        result=await self.request('one',action='start',station='ne');ident=result[1]['active']['id']
        status=(await self.request('one',station='sw'))[1]
        self.assertTrue(status['busy_other_station']);self.assertIsNone(status['active'])
        self.assertEqual((await self.request('one',action='stop',capture_id=ident,station='sw'))[0],'error')
        self.assertFalse(self.h.manual.active['web:one']['stop'].is_set())
        self.assertEqual((await self.request('one',action='stop',capture_id=ident,station='ne'))[0],'ok')
        self.assertEqual((await self.request('one',action='start',station='unknown'))[0],'error')

if __name__=='__main__':unittest.main()
