/* Local UI fixture only. No HA, VTO, PBX or Tailscale connection is made. */
const fs=require('node:fs'),path=require('node:path'),http=require('node:http'),assert=require('node:assert/strict');
const {chromium}=require(process.env.INTERCOM_PLAYWRIGHT || 'playwright');
const root=path.resolve(process.argv[2] || 'build/config/ha');
const config=JSON.parse(fs.readFileSync(path.join(root,'jarvis-sip-pilot/browser-config.json'),'utf8'));
config.users=[config.users[0]];
const html=`<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1"><home-assistant></home-assistant><script>
window.sockets=0;window.offers=[];window.requests=[];window.rows=[];
window.WebSocket=class {static OPEN=1;static CONNECTING=0;static CLOSED=3;readyState=0;constructor(){window.sockets++;}send(){}close(){this.readyState=3;}};
document.querySelector('home-assistant').hass={user:{id:${JSON.stringify(config.users[0].ha_username)},name:'Alex'},auth:{data:{access_token:'fixture-only'}},states:{},
 callWS:async req=>{requests.push(req);if(req.type.endsWith('/ringing'))return {connected:true,calls:offers,stations:['sw','ne']};if(req.type.endsWith('/capture'))return {active:null,latest:null};return {calls:rows,connected:true};}};
customElements.define('webrtc-camera',class extends HTMLElement {constructor(){super();this.video=document.createElement('video');}setConfig(c){this.config=c;}ondisconnect(){}});
</script>`;
const server=http.createServer((req,res)=>{
 const name=req.url.split('?')[0];
 if(name==='/api/sip-core/config'){res.setHeader('content-type','application/json');return res.end(JSON.stringify(config));}
 if(name==='/'){res.setHeader('content-type','text/html');return res.end(html);}
 const file=name==='/sip.js'?path.join(root,'custom_components/sip_core/www/sip_core.js'):path.join(root,'www/jarvis',path.basename(name));
 if(!fs.existsSync(file)){res.statusCode=404;return res.end();}
 res.setHeader('content-type','text/javascript');res.end(fs.readFileSync(file));
});
(async()=>{
 await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
 let browser;
 try{
  browser=await chromium.launch({headless:true,...(process.env.INTERCOM_CHROMIUM?{executablePath:process.env.INTERCOM_CHROMIUM}:{}),args:['--no-sandbox','--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream']});
  const page=await browser.newPage({viewport:{width:390,height:844}}),errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.goto('http://127.0.0.1:'+server.address().port);
  await page.evaluate(async()=>{await Promise.all([import('/sip.js'),import('/sip.js?v=fixture')]);await import('/intercom-card.js');});
  await page.waitForFunction(()=>window.sipCore?.ua);
  await page.evaluate(()=>{
   window.sipCore.ua.isRegistered=()=>true;
   const card=document.createElement('intercom-card');card.setConfig({});card.hass=document.querySelector('home-assistant').hass;document.body.append(card);
   window.view=card.view;window.callView=view.shadowRoot.querySelector('jarvis-call-screen');
  });
  assert.equal(await page.evaluate(()=>window.sockets),1,'duplicate SIP clients');
  assert.equal(await page.locator('#remoteAudio').count(),1,'duplicate audio elements');
  assert.equal(await page.locator('jarvis-gate-station').count(),2);
  await page.evaluate(()=>{window.offers=[{id:'one',station:'ne',pickup:'*99112345.10',expires_at:Date.now()/1000+30}];return callView.poll();});
  await page.locator('jarvis-call-screen dialog').waitFor({state:'visible'});
  assert.match(await page.locator('jarvis-call-screen h2').textContent(),/Eingang 2/);
  await page.evaluate(()=>{window.dials=[];window.sipCore.startCall=async number=>dials.push(number);});
  await page.locator('jarvis-call-screen .accept').click();
  assert.deepEqual(await page.evaluate(()=>window.dials),['*99112345.10']);
  await page.evaluate(()=>{callView.hide();window.offers=[];return callView.poll();});
  // Manual media uses the same authenticated list/player path as call recordings.
  await page.evaluate(()=>{
   const list=view.shadowRoot.querySelector('jarvis-call-history');
   list.rows=[{id:'mobile_alex_0123456789abcdef0123456789abcdef',kind:'manual',camera_name:'Kamera Test',media_type:'photo',video:'ready',status:'saved',floors:['r1'],started_at:Date.now()/1000,expires_at:Date.now()/1000+1000}];list.draw();
  });
  assert.match(await page.locator('jarvis-call-history .rows').textContent(),/Kamera Test/);
  assert.match(await page.locator('jarvis-call-history .rows').textContent(),/Foto ansehen/);
  const dashboard=JSON.parse(fs.readFileSync(path.join(root,'intercom-dashboard.yaml'),'utf8'));
  const echo=dashboard.views.find(v=>v.path==='audio-test').cards.find(c=>c.type==='custom:sip-call-button');
  await page.evaluate(config=>{
   const card=document.createElement('sip-call-button');card.setConfig(config);document.body.append(card);
  },echo);
  await page.locator('sip-call-button ha-card').click();
  assert.deepEqual(await page.evaluate(()=>window.dials),['*99112345.10','*990']);
  assert.deepEqual(errors,[]);
  console.log('PASS single SIP client/audio element, generated standalone card, second entrance caller, exact pickup, manual photo row, configured echo action; local fixture only.');
 }finally{if(browser)await browser.close();await new Promise(resolve=>server.close(resolve));}
})().catch(e=>{console.error(e);process.exitCode=1;});
