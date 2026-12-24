"""Offline pilot candidate: expose only the authenticated HA user's SIP account.
Not installed. Must be integrated and tested against the pinned SIP Core build.
"""
from copy import deepcopy
import re
PUBLIC_OPTIONS = {'custom_wss_url','pbx_server','ice_config','popup_config','door_extensions',
                  'popup_override_component','incomingRingtoneUrl','outgoingRingtoneUrl'}

def select_user_config(config, user_id):
    if not isinstance(config, dict) or not isinstance(config.get('users'), list):
        raise ValueError('Invalid SIP configuration')
    if not isinstance(user_id, str) or not user_id:
        raise PermissionError('No assigned SIP account')
    matches = [u for u in config['users'] if isinstance(u, dict) and u.get('ha_username') == user_id]
    if not matches:
        raise PermissionError('No assigned SIP account')
    if len(matches) != 1:
        raise ValueError('Ambiguous SIP assignment')
    own = matches[0]
    if not isinstance(own.get('extension'), str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}', own['extension']):
        raise ValueError('Invalid SIP extension')
    if not isinstance(own.get('password'), str) or not own['password']:
        raise ValueError('Missing SIP credential')
    overrides = own.get('overrides', {})
    if not isinstance(overrides, dict):
        raise ValueError('Invalid per-user configuration')
    result = {k:deepcopy(v) for k,v in config.items() if k in PUBLIC_OPTIONS}
    result.update({k:deepcopy(v) for k,v in overrides.items() if k in PUBLIC_OPTIONS})
    result['users'] = [{k:deepcopy(own[k]) for k in ('ha_username','extension','password','display_name') if k in own}]
    result['auto_answer'] = False
    result['sip_video'] = False  # Pilot: camera image remains in existing Jarvis stream.
    return result
