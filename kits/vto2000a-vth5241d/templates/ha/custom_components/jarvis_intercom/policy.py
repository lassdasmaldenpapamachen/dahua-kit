"""Pure per-floor retention and authorization policy. UTC epoch seconds."""
DAY = 86400
FLOORS = {'r1', 'r2', 'r3'}

def allowed_scope(user_id, scope, owner, users):
    return (scope == 'all' and user_id == owner) or (scope in FLOORS and (user_id == owner or users.get(user_id) == scope))

def visible(row, scope):
    return scope == 'all' or scope in row['floors']

def expiry(row, floor=None):
    if row.get('kind') == 'manual':
        return row['started_at'] + 14 * DAY
    if not row.get('station'):
        return None
    if row.get('answered_at') is not None and row.get('ended_at') is not None:
        return row['ended_at'] + 2 * DAY
    cap = row['started_at'] + 14 * DAY
    def per_floor(f):
        seen = row.get('seen', {}).get(f)
        return min(cap, seen + 2 * DAY) if seen is not None else cap
    if floor:
        return per_floor(floor)
    return max((per_floor(f) for f in row['floors']), default=cap)

def mark_seen(row, scope, now):
    if not visible(row, scope) or row.get('ended_at') is None:
        return False
    # The central scope has an independent read state. Retention only reads r1-r3.
    deadline = expiry(row, None if scope == 'all' else scope)
    if deadline is not None and now >= deadline:
        return False
    if scope in row.setdefault('seen', {}):
        return False
    row['seen'][scope] = now
    return True
