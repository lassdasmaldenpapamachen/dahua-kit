"""Read-only, floor-scoped pickup offers. Asterisk remains the final arbiter."""
import re
import time

STATIONS = {'@D1_NUMBER@': 'sw', '@D2_NUMBER@': 'ne'}
ROOMS = {'@R1_NUMBER@': 'r1', '@R2_NUMBER@': 'r2', '@R3_NUMBER@': 'r3'}


def ringing_calls(rows, scope, connected, now=None):
    # Security: callers must also pass History.authorized before this is used.
    # The WS boundary resolves the owner's "all" view to their own phone's floor.
    # Source is the authenticated PBX endpoint; caller display text is not authority.
    if not connected or scope not in ROOMS.values():
        return []
    now = time.time() if now is None else now
    result = []
    for row in rows.values():
        linked = row.get('linkedid', '')
        station = STATIONS.get(row.get('source_endpoint'))
        addressed = (row.get('kind') == 'room' and ROOMS.get(row.get('destination')) == scope
                     or row.get('kind') == 'house' and row.get('destination') == '@HOUSE_NUMBER@')
        if (not station or row.get('station') != station
                or scope not in row.get('floors', []) or not addressed
                or row.get('status') != 'ringing'
                or row.get('answered_at') is not None or row.get('ended_at') is not None
                or not 0 <= now - row['started_at'] < 30
                or not isinstance(linked, str) or not re.fullmatch(r'[0-9]+\.[0-9]+', linked)):
            continue
        result.append({'id': row['id'], 'station': station,
                       'pickup': '*991' + linked, 'expires_at': row['started_at'] + 30})
    return result
