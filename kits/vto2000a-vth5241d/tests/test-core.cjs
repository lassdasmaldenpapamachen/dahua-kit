const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
const ts=require(__dirname+'/../source/sipcore/node_modules/typescript');
let src=fs.readFileSync(__dirname+'/../source/sipcore/src/sip-core.ts','utf8').split('/** @hidden */')[0];
let user='owner',timers=[],starts=0;
const audio={paused:false,pause(){this.paused=true;},srcObject:null};
class UA { constructor(){this.handlers={};}on(k,f){this.handlers[k]=f;}start(){starts++;}stop(){} }
const testExports={};
const ctx={exports:testExports,require:n=>n.includes('package.json')?{version:'test'}:{UA,WebSocketInterface:class{}},console:{info(){},warn(){},debug(){},error(){}},document:{getElementById:()=>audio,visibilityState:'visible',querySelector:()=>({hass:{user:{id:user}}}),addEventListener(){}},window:{dispatchEvent(){},addEventListener(){}},Event:class{},setTimeout:f=>(timers.push(f),timers.length),clearTimeout(){},setInterval:()=>1,clearInterval(){}};
vm.runInNewContext(ts.transpileModule(src,{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022,esModuleInterop:true}}).outputText,ctx);
const C=testExports.SIPCore;
(async()=>{
 const c=new C();c.initialUserId='owner';c.user={password:'fake',extension:'test'};c.config={users:[],pbx_server:'example.invalid'};c.ua=c.setupUA();
 c.ua.handlers.registrationFailed({cause:'Connection Error'});c.stopClient();timers.forEach(f=>f());assert.equal(starts,0);assert.equal(c.userIsCurrent(),false);
 const d=new C();d.initialUserId='owner';d.user={password:'fake'};d.config={users:[]};d.ua={stop(){}};
 let release,answers=0,stopped=0;const session={isInProgress:()=>true,direction:'incoming',isEstablished:()=>false,answer:()=>answers++};d.RCSession=null;d.RTCSession=session;
 d.callOptions=()=>new Promise(r=>release=r);const pending=d.answerCall();d.RTCSession=null;release({mediaStream:{getTracks:()=>[{stop:()=>stopped++}]}});await pending;assert.equal(answers,0);assert.equal(stopped,1);

 audio.paused=false;const media=new C();media.remoteAudioStream={};media.initialUserId='owner';media.mediaSince=Date.now();
 const track={kind:'audio',readyState:'live'};
 const pc={connectionState:'connected',getSenders:()=>[{track}],getStats:async()=>new Map([['a',{type:'outbound-rtp',kind:'audio',packetsSent:20}],['b',{type:'inbound-rtp',kind:'audio',packetsReceived:30}]])};
 media.RTCSession={connection:pc,isMuted:()=>({audio:false})};
 await media.sampleMedia();assert.equal(media.mediaStatus.state,'connected');
 media.mediaSince=Date.now()-20000;media.mediaLastTx=0;await media.sampleMedia();assert.equal(media.mediaStatus.state,'failed');
 media.RTCSession.isMuted=()=>({audio:true});await media.sampleMedia();assert.equal(media.mediaStatus.state,'connected');
 media.resetMedia();assert.equal(media.mediaStatus.state,'idle');

 // Returning to a live call must preserve its identity; dead media must free it.
 const recovery=new C();recovery.initialUserId='owner';recovery.user={password:'fake'};recovery.config={users:[]};recovery.ua={isRegistered:()=>true,start(){},stop(){}};
 let resumed=0,ended=0;recovery.resumeAudio=async()=>{resumed++;};
 const active={connection:{connectionState:'connected'},isEnded:()=>false,isEstablished:()=>true,terminate(){ended++;}};
 recovery.RTCSession=active;recovery.recoverVisibleCall();assert.equal(recovery.RTCSession,active);assert.equal(resumed,1);assert.equal(ended,0);
 const stale={...active,connection:{connectionState:'closed'}};recovery.RTCSession=stale;recovery.recoverVisibleCall();assert.equal(recovery.RTCSession,null);assert.equal(ended,1);assert.match(recovery.callNotice,/unterbrochen/);
 recovery.RTCSession=active;recovery.finishSession(stale);assert.equal(recovery.RTCSession,active,'Late end event must not erase a replacement session');
 const waiting=new C();waiting.initialUserId='owner';waiting.ua={call(){throw Error('must not start over a new incoming call');}};
 let releaseStart,trackStops=0;waiting.callOptions=()=>new Promise(r=>releaseStart=r);const dial=waiting.startCall('2001');waiting.RTCSession=active;releaseStart({mediaStream:{getTracks:()=>[{stop(){trackStops++;}}]}});await dial;assert.equal(trackStops,1);
 const door=new C();door.initialUserId='owner';door.config={door_extensions:['2001','2002']};door.ua={call(){}};
 const profiles=[];door.callOptions=async receive=>{profiles.push(receive);return {};};
 for(const target of ['2001','2002','*990','*99112345.1'])await door.startCall(target);
 assert.deepEqual(profiles,[true,true,false,false]);
 user='other';assert.equal(d.userIsCurrent(),false);

 console.log('PASS lifecycle, cancelled answer, account guard; bidirectional media readiness, stalled transmit failure, deliberate mute, reset.');
})().catch(e=>{console.error(e);process.exitCode=1;});
