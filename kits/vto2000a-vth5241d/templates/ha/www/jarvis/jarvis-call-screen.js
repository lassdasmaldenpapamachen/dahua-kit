// Origami's call surface. Opening it never answers or starts a call.
import {CALL_STATIONS, pickupNumber, rememberPickup, callStation} from './jarvis-intercom-stations.js?v=20261204-rollout1';
const icon = name => `<ha-icon icon="mdi:${name}" aria-hidden="true"></ha-icon>`;

class JarvisCallScreen extends HTMLElement {
 constructor() {
  super(); this.attachShadow({mode:'open'}); this.ignored = new Set(); this.scope = null; this.station = 'sw'; this.enabledStations=['sw'];
  this.shadowRoot.innerHTML = `<style>
   :host{display:block;color:var(--primary-text-color,#30312e);font:500 14px Montserrat,sans-serif}
   *{box-sizing:border-box}[hidden]{display:none!important}
   button{font:inherit;color:inherit;cursor:pointer;border:0;min-height:48px}
   button:focus-visible{outline:3px solid var(--primary-color,#356757);outline-offset:4px}
   button:disabled{opacity:.5;cursor:default}ha-icon{display:inline-flex;--mdc-icon-size:26px}
   .reopen{display:flex;align-items:center;justify-content:space-between;gap:16px;margin-bottom:20px;padding:12px 16px;background:var(--fill-subtle,#e8e8df);border-radius:12px}
   .reopen button{background:transparent;text-decoration:underline;text-underline-offset:4px}
   dialog{position:fixed;inset:0;width:100vw;max-width:none;height:100dvh;max-height:none;margin:0;padding:0;border:0;border-radius:0;color:#f8f8f5;background:#080d0c;overflow:hidden;font:inherit}
   dialog::backdrop{background:#101510}dialog[open]{display:flex;flex-direction:column}
   ::selection{background:var(--accent-color-background,#c9dece)}
   header{position:relative;z-index:2;display:flex;align-items:center;justify-content:space-between;gap:20px;padding:calc(16px + env(safe-area-inset-top)) max(20px,env(safe-area-inset-right)) 24px max(20px,env(safe-area-inset-left));flex:none;background:linear-gradient(#080d0ce8 0 calc(100% - 18px),#080d0c00)}
   h2{margin:0;font-size:26px;line-height:1.2;font-weight:700;letter-spacing:-.02em}
   .status{margin:6px 0 0;font-size:14px;line-height:1.5;max-width:65ch}
   .minimize{width:48px;flex:none;border-radius:50%;background:#17231fe6;color:#fff}
   .camera{position:absolute;inset:0;display:grid;place-items:center;overflow:hidden;background:#080d0c;color:#f1f5f2}
   .camera webrtc-camera{position:absolute;inset:0;display:block;width:100%;height:100%}
   .picture-state{position:relative;z-index:1;margin:16px;padding:12px 16px;text-align:center;line-height:1.6;background:#17231fee;border-radius:8px;max-width:30ch}
   .picture-state button{display:block;margin:4px auto 0;padding:0 12px;background:transparent;color:inherit;text-decoration:underline;text-underline-offset:4px}
   footer{position:relative;z-index:2;margin-top:auto;flex:none;padding:42px max(20px,env(safe-area-inset-right)) calc(20px + env(safe-area-inset-bottom)) max(20px,env(safe-area-inset-left));text-align:center;background:linear-gradient(#080d0c00,#080d0ce8 40px)}
   .message{margin:0 auto 16px;max-width:50ch;line-height:1.5}.message:empty{display:none}
   .actions{display:flex;justify-content:center;align-items:stretch;gap:20px;max-width:480px;margin:auto}
   .action{display:flex;flex:1;flex-direction:column;align-items:center;justify-content:center;gap:10px;min-width:0;max-width:160px;padding:14px 8px;border-radius:16px;line-height:1.4;font-weight:700}
   .accept{background:#d4e5cf;color:#193c24}.end{background:#b43832;color:#fff}.mute,.done,.resume{background:#fff;color:#30312e}
   .mute[aria-pressed=true]{background:#fff;color:#30312e;box-shadow:inset 0 0 0 3px #8e7024}
   .capture-tools{display:flex;justify-content:center;align-items:center;gap:12px;margin:0 auto 16px}
   .capture-tools button{display:inline-flex;align-items:center;justify-content:center;gap:8px;min-width:48px;padding:10px 12px;border-radius:50px;background:#17231fe6;color:#fff}
   .capture-tools .record[aria-pressed=true]{background:#b43832}.record-time{font-variant-numeric:tabular-nums;font-size:13px}
   .capture-note{font-size:13px;line-height:1.5;margin:0 auto 12px;max-width:45ch}.capture-note:empty{display:none}
   .reopen{background:var(--accent-color-background,#e1eadc);color:var(--primary-text-color,#30312e)}
   .reopen-copy{display:grid;grid-template-columns:28px 1fr;gap:2px 12px;text-align:left}.reopen-copy ha-icon{grid-row:1/3;align-self:center}.reopen-copy strong{font-size:16px}.reopen-copy span{font-size:13px;line-height:1.5}
   button:hover:not(:disabled){filter:brightness(.94)}
   @media(max-width:360px){header{padding-left:16px;padding-right:16px}footer{padding-left:16px;padding-right:16px}.actions{gap:12px}.action{font-size:13px}}
   @media(orientation:landscape) and (max-height:520px){header{padding-top:8px;padding-bottom:8px;background:linear-gradient(#080d0ce8 0 calc(100% - 8px),#080d0c00)}h2{font-size:20px}.status{margin-top:3px}footer{padding-top:28px;padding-bottom:max(10px,env(safe-area-inset-bottom));background:linear-gradient(#080d0c00,#080d0ce8 24px)}.action{flex-direction:row;padding:10px;gap:8px}.camera{min-height:80px}}
  </style>
  <div class="reopen" hidden><div class="reopen-copy">${icon('phone-incoming')}<strong>@D1_TITLE@ ruft an</strong><span>Livebild öffnen und Anruf annehmen</span></div><button aria-label="Anrufansicht öffnen">${icon('arrow-top-right')}</button></div>
  <dialog aria-labelledby="caller" aria-describedby="call-status">
   <header><div><h2 id="caller">@D1_TITLE@</h2><p id="call-status" class="status" role="status" aria-live="polite"></p></div><button class="minimize" aria-label="Anrufansicht ausblenden" title="Anrufansicht ausblenden">${icon('eye-off-outline')}</button></header>
   <div class="camera"><div class="picture-state"><span>Livebild verbindet …</span><button hidden>Bild neu verbinden</button></div></div>
   <footer><p class="message" role="status" aria-live="polite"></p><p class="capture-note" role="status" aria-live="polite"></p><div class="capture-tools" role="group" aria-label="Aufnahme speichern">
    <button class="photo" aria-label="Foto speichern" title="Foto speichern">${icon('camera-outline')}</button>
    <button class="record" aria-label="Video aufnehmen" title="Video aufnehmen" aria-pressed="false">${icon('video-outline')}<span class="record-time" hidden></span></button>
   </div><div class="actions">
    <button class="action end">${icon('phone-hangup')}<span>Ablehnen</span></button>
    <button class="action accept" autofocus>${icon('phone')}<span>Annehmen</span></button>
    <button class="action mute" aria-pressed="false" hidden>${icon('microphone')}<span>Stumm</span></button>
    <button class="action resume" hidden>${icon('volume-high')}<span>Ton einschalten</span></button>
    <button class="action done" hidden>${icon('check')}<span>Schließen</span></button>
   </div></footer>
  </dialog>`;
  this.dialog = this.shadowRoot.querySelector('dialog');
  this.el = q => this.shadowRoot.querySelector(q);
  this.el('.accept').onclick = () => this.accept();
  this.el('.end').onclick = () => this.end();
  this.el('.mute').onclick = () => this.mute();
  this.el('.resume').onclick = () => this.resume();
  this.el('.photo').onclick = () => this.capture('snapshot');
  this.el('.record').onclick = () => this.capture(this.captureState?.active?.media_type==='video'?'stop':'start');
  this.el('.minimize').onclick = this.el('.done').onclick = () => this.hide();
  this.el('.reopen button').onclick = () => this.show();
  this.el('.picture-state button').onclick = () => {this.stopCamera();this.mountCamera();};
  this.dialog.addEventListener('cancel', e => {e.preventDefault();this.hide();});
 }
 set hass(h) {if(this._hass?.user?.id!==h?.user?.id){this.captureState=null;this.captureError='';this.offer=null;this.pollGeneration=(this.pollGeneration||0)+1;}this._hass=h;if(this.player)this.player.hass=h;this.update();}
 configure(scope) {if(this.scope!==scope){this.scope=scope;this.offer=null;this.captureState=null;this.poll();}}
 connectedCallback() {
  this.onUpdate=()=>this.update();
  this.onPresent=e=>{if(this.localSession()){e.preventDefault();this.update();}};
  this.onVisibility=()=>{if(!document.hidden){this.poll();this.pollCapture();this.update();if(this.localSession())this.show();}};
  window.addEventListener('sipcore-update',this.onUpdate);
  window.addEventListener('sipcore-call-started',this.onUpdate);
  window.addEventListener('jarvis-call-present',this.onPresent);
  document.addEventListener('visibilitychange',this.onVisibility);
  window.addEventListener('pageshow',this.onVisibility);
  this.clock=setInterval(()=>{this.update();this.poll();if(this.dialog.open||this.captureState?.active)this.pollCapture();},1000);this.poll();this.update();
 }
 disconnectedCallback() {
  clearInterval(this.clock);window.removeEventListener('sipcore-update',this.onUpdate);
  window.removeEventListener('sipcore-call-started',this.onUpdate);
  window.removeEventListener('jarvis-call-present',this.onPresent);
  document.removeEventListener('visibilitychange',this.onVisibility);
  window.removeEventListener('pageshow',this.onVisibility);
  this.dialog.close();this.stopCamera();this.pollGeneration=(this.pollGeneration||0)+1;
 }
 localSession() {
  const c=window.sipCore;
  return callStation(c)?c.RTCSession:null;
 }
 usableOffer() {return this.offer&&this.offer.expires_at*1000>Date.now()&&!this.ignored.has(this.offer.pickup)?this.offer:null;}
 async poll() {
  if(this.polling||!this.isConnected||document.hidden||!this._hass?.callWS||!['all','r1','r2','r3'].includes(this.scope))return;
  this.polling=true;const scope=this.scope,generation=this.pollGeneration||0;
  try {
   const data=await this._hass.callWS({type:'jarvis_intercom/ringing',scope});
   if(!this.isConnected||generation!==(this.pollGeneration||0)||scope!==this.scope)return;
   this.enabledStations=(data.stations||['sw']).filter(s=>CALL_STATIONS[s]);
   const offers=data.connected?(data.calls||[]).filter(o=>CALL_STATIONS[o.station]&&pickupNumber.test(o.pickup)&&!this.ignored.has(o.pickup)):[];
   offers.forEach(rememberPickup);this.offer=offers.find(o=>o.id===this.offer?.id)||offers[0]||null;
  } catch {this.offer=null;} finally {this.polling=false;this.update();}
 }
 selectStation(station) {
  if(!CALL_STATIONS[station]||station===this.station)return;
  this.station=station;this.captureGeneration=(this.captureGeneration||0)+1;this.captureState=null;this.captureError='';
  this.stopCamera();if(this.dialog.open){this.mountCamera();this.pollCapture();}
 }
 show() {
  if(!this.isConnected||this.dialog.open)return;
  this.minimized=false;this.previousFocus=this.getRootNode().activeElement;
  this.dialog.showModal();this.mountCamera();this.pollCapture();this.update();
 }
 hide() {this.minimized=true;this.dialog.close();this.stopCamera();this.update();this.previousFocus?.focus?.();}
 async mountCamera() {
  if(this.player||!this.dialog.open)return;
  const generation=this.cameraGeneration=(this.cameraGeneration||0)+1;this.cameraStarted=Date.now();
  try {
   await Promise.race([customElements.whenDefined('webrtc-camera'),new Promise((_,reject)=>setTimeout(()=>reject(new Error('camera unavailable')),10000))]);
   if(generation!==this.cameraGeneration||!this.dialog.open||!this.isConnected)return;
   const p=document.createElement('webrtc-camera');
   p.setConfig({type:'custom:webrtc-camera',url:CALL_STATIONS[this.station].stream,media:'video',muted:true,ui:false,digital_ptz:false,background:false,intersection:0,
    style:':host{display:block;width:100%;height:100%}.header,.ui{display:none!important}ha-card{height:100%;border:0!important;border-radius:0!important;background:#080d0c}.player,.ptz-transform{width:100%;height:100%}video{display:block;width:100%;height:100%;max-height:none;object-fit:cover}'});
   p.hass=this._hass;this.player=p;this.el('.camera').prepend(p);
   if(p.video){p.video.muted=true;p.video.controls=false;p.video.removeAttribute('controls');}
  } catch {if(generation===this.cameraGeneration)this.cameraStarted=0;}
  this.update();
 }
 stopCamera() {this.cameraGeneration=(this.cameraGeneration||0)+1;this.player?.ondisconnect?.();this.player?.remove();this.player=null;}
 async accept() {
  const c=window.sipCore,offer=this.usableOffer();
  if(this.busy||!c?.ua?.isRegistered())return;
  const incoming=this.localSession()&&c.callState==='incoming';
  if(!incoming&&(c.callState!=='idle'||!offer))return;
  this.busy=true;this.message='';this.accepting=true;
  const key=incoming?this.localSession().data?.jarvisPickup:offer?.pickup;
  if(key){this.acceptedPickup=key;this.ignored.add(key);}if(!incoming)rememberPickup(offer);
  this.update();
  try {
   if(incoming)await c.answerCall();
   // Security: only an explicit tap uses the server's scoped, exact-call offer.
   // Pickup rechecks the ringing state atomically at the PBX after microphone permission.
   else await c.startCall(offer.pickup);
  } catch {if(this.acceptedPickup)this.ignored.delete(this.acceptedPickup);this.message='Audio konnte nicht gestartet werden. Mikrofonberechtigung prüfen.';}
  finally {this.busy=false;this.accepting=false;this.update();}
 }
 async end() {
  if(this.busy)return;
  const key=this.localSession()?.data?.jarvisPickup||this.offer?.pickup;
  if(key)this.ignored.add(key);
  this.busy=true;
  try {if(this.localSession())await window.sipCore.endCall();}
  catch {this.message='Auflegen fehlgeschlagen. Bitte erneut versuchen.';}
  finally {this.busy=false;this.update();}
 }
 failed(session,event) {
  if(this.lastSession!==session)return;
  const retryable=['User Denied Media Access','WebRTC Error'].includes(event.cause);
  if(retryable){
   // A retry is still gated by a fresh, authorized, unexpired offer and PBX Pickup.
   if(this.acceptedPickup)this.ignored.delete(this.acceptedPickup);
   this.message=event.cause==='User Denied Media Access'?'Mikrofonfreigabe fehlt. Bitte Mikrofon erlauben und erneut annehmen.':'Audio konnte nicht gestartet werden. Bitte erneut annehmen.';
  } else if(!['Canceled','Rejected'].includes(event.cause)) {
   this.message='Ruf konnte nicht angenommen werden. Er wurde möglicherweise bereits beendet oder anderweitig angenommen.';
  }
  this.update();
 }
 mute() {
  const c=window.sipCore;if(!this.localSession()?.isEstablished())return;
  if(c.RTCSession.isMuted().audio)c.RTCSession.unmute({audio:true});else c.RTCSession.mute({audio:true});this.update();
 }
 async resume() {try {await window.sipCore?.resumeAudio();}catch {this.message='Ton konnte nicht eingeschaltet werden. Bitte erneut versuchen.';}this.update();}
 async pollCapture() {
  if(this.capturePolling||this.captureBusy||!this.isConnected||document.hidden||!['all','r1','r2','r3'].includes(this.scope)||!this._hass?.callWS)return;
  this.capturePolling=true;
  const user=this._hass.user?.id,scope=this.scope,station=this.station,generation=this.captureGeneration||0;
  try {const state=await this._hass.callWS({type:'jarvis_intercom/capture',scope,station});if(this.isConnected&&user===this._hass.user?.id&&scope===this.scope&&generation===(this.captureGeneration||0))this.captureState=state;}
  catch {if(generation===(this.captureGeneration||0))this.captureState=null;}
  finally {this.capturePolling=false;this.update();}
 }
 async capture(action) {
  if(this.captureBusy||!this.captureState)return;
  const user=this._hass.user?.id,scope=this.scope,station=this.station;
  this.captureGeneration=(this.captureGeneration||0)+1;
  this.captureBusy=true;this.captureError='';this.update();
  try {
   const request={type:'jarvis_intercom/capture',scope:this.scope,station,action};
   if(action==='stop')request.capture_id=this.captureState.active?.id;
   const state=await this._hass.callWS(request);
   if(user===this._hass.user?.id&&scope===this.scope&&station===this.station)this.captureState=state;
  } catch {if(user===this._hass.user?.id&&scope===this.scope&&station===this.station)this.captureError='Aufnahme nicht möglich. Bitte erneut versuchen.';}
  finally {this.captureBusy=false;this.update();}
 }
 update() {
  const c=window.sipCore,local=this.localSession(),offer=this.usableOffer();
  const incoming=!!local&&c.callState==='incoming',established=!!local?.isEstablished();
  const target=callStation(c)||offer?.station;if(target)this.selectStation(target);
  const name=CALL_STATIONS[this.station].name;this.el('#caller').textContent=name;
  if(local&&this.session!==local){
   this.session=local;this.lastSession=local;this.hadConnection=false;this.message='';this.minimized=false;
   this.acceptedPickup=pickupNumber.test(c.remoteExtension||'')?c.remoteExtension:local.data?.jarvisPickup;
   local.on('failed',event=>this.failed(local,event));
   if(incoming||this.accepting||established)this.show();
  }
  if(established&&c.mediaStatus?.state==='connected')this.hadConnection=true;
  if(!local&&this.session){this.session=null;if(this.acceptedPickup)this.ignored.add(this.acceptedPickup);}
  if(this.usableOffer()&&offer&&!local&&(!c||c.callState==='idle')&&this.presentedId!==offer.id&&!this.accepting){this.presentedId=offer.id;if(offer.pickup!==this.acceptedPickup)this.message='';this.hadConnection=false;this.minimized=false;this.show();}
  const pending=!local&&!this.accepting?this.usableOffer():null;
  const active=!!local||!!pending||this.accepting;
  this.el('.reopen').hidden=this.dialog.open||!active;
  this.el('.reopen strong').textContent=established?'Gespräch mit '+name:incoming||pending?name+' ruft an':'Verbindung zu '+name;
  this.el('.reopen span').textContent=established?'Gespräch läuft · Anrufansicht öffnen':incoming||pending?'Livebild öffnen und Anruf annehmen':'Anrufansicht öffnen';
  let status='Ruf nicht mehr verfügbar';
  if(incoming||pending)status='Eingehender Anruf';
  else if(active)status=established&&c.mediaStatus?.state==='connected'?`Gespräch verbunden · ${c.callDuration||'0:00'}`:'Verbinde Audio …';
  else if(this.hadConnection)status='Gespräch beendet';
  this.el('.status').textContent=status;
  this.el('.message').textContent=this.message||(active&&c?.mediaStatus?.state==='failed'?c.mediaStatus.error:pending&&!c?.ua?.isRegistered()?'Telefonie verbindet …':'' );
  const accept=this.el('.accept'),end=this.el('.end'),mute=this.el('.mute');
  accept.hidden=!(incoming||pending);accept.disabled=this.busy||!c?.ua?.isRegistered()||(!!c&&c.callState!=='idle'&&!incoming);
  end.hidden=!active;end.disabled=this.busy;end.querySelector('span').textContent=incoming||pending?'Ablehnen':established?'Auflegen':'Abbrechen';
  mute.hidden=!established;const muted=established&&c.RTCSession.isMuted().audio;
  mute.setAttribute('aria-pressed',String(!!muted));mute.querySelector('span').textContent=muted?'Mikrofon an':'Stumm';mute.querySelector('ha-icon').setAttribute('icon',muted?'mdi:microphone-off':'mdi:microphone');
  this.el('.resume').hidden=!established||!c.playbackBlocked;
  this.el('.done').hidden=active;
  const capture=this.captureState?.active,latest=this.captureState?.latest,recording=capture?.media_type==='video';
  this.el('.photo').disabled=this.captureBusy||!this.captureState||this.captureState.busy_other_station||!!capture;
  const record=this.el('.record');record.disabled=this.captureBusy||!this.captureState||this.captureState.busy_other_station||(!!capture&&!recording);
  record.setAttribute('aria-pressed',String(!!recording));record.setAttribute('aria-label',recording?'Videoaufnahme stoppen':'Video aufnehmen');record.title=recording?'Videoaufnahme stoppen':'Video aufnehmen';
  record.querySelector('ha-icon').setAttribute('icon',recording?'mdi:stop':'mdi:video-outline');
  const seconds=recording?Math.max(0,Math.floor(Date.now()/1000-capture.started_at)):0;
  this.el('.record-time').hidden=!recording;this.el('.record-time').textContent=`${Math.floor(seconds/60)}:${String(seconds%60).padStart(2,'0')}`;
  this.el('.capture-note').textContent=this.captureError||(this.captureState?.busy_other_station?'Aufnahme am anderen Eingang läuft. Dort kannst du sie stoppen.':capture?(recording?'Videoaufnahme läuft · maximal 5 Minuten':'Foto wird gespeichert …'):latest&&Date.now()/1000-(latest.ended_at||0)<10?(latest.status==='saved'?(latest.media_type==='photo'?'Foto gespeichert':'Video gespeichert'):'Aufnahme konnte nicht gespeichert werden.'):'');
  const video=this.player?.video,live=video&&video.readyState>=2&&!video.paused;
  this.el('.picture-state').hidden=!!live;
  const failed=this.dialog.open&&Date.now()-(this.cameraStarted||0)>10000;
  this.el('.picture-state span').textContent=failed?'Livebild nicht verfügbar. Du kannst den Anruf trotzdem annehmen.':'Livebild verbindet …';
  this.el('.picture-state button').hidden=!failed;
 }
}
if(!customElements.get('jarvis-call-screen'))customElements.define('jarvis-call-screen',JarvisCallScreen);
