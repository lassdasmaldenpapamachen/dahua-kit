// Shared call identity keeps both gate cards and the full-screen video on one entrance.
export const CALL_STATIONS = Object.freeze({
 sw: {name:'@D1_TITLE@', extension:'@D1_NUMBER@', stream:'gate_southwest'},
 ne: {name:'@D2_TITLE@', extension:'@D2_NUMBER@', stream:'gate_northeast'},
});
export const pickupNumber = /^\*991[0-9]+\.[0-9]+$/;
const pickups = new Map();
export function rememberPickup(offer) {
 if(!CALL_STATIONS[offer?.station] || !pickupNumber.test(offer?.pickup || ''))return;
 pickups.set(offer.pickup,offer.station);
 while(pickups.size>16)pickups.delete(pickups.keys().next().value);
}
export function callStation(core) {
 if(!core?.RTCSession || core.callState==='idle')return null;
 const direct=Object.keys(CALL_STATIONS).find(k=>CALL_STATIONS[k].extension===core.remoteExtension);
 if(direct)return direct;
 const session=core.RTCSession,key=pickupNumber.test(core.remoteExtension || '')?core.remoteExtension:session.data?.jarvisPickup;
 // UI correlation only. Authorization and atomic first-answer handling stay in Asterisk.
 if(!pickupNumber.test(key || ''))return null;
 if(!session.data)session.data={};
 if(!session.data.jarvisStation && pickups.has(key))session.data.jarvisStation=pickups.get(key);
 return CALL_STATIONS[session.data.jarvisStation]?session.data.jarvisStation:null;
}
