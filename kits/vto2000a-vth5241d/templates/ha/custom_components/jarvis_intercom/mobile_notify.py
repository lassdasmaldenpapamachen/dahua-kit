"""Floor-scoped gate notifications. Opening the dashboard never answers a call."""
import asyncio
import logging

_LOGGER = logging.getLogger(__name__)
URL = '/jarvis/security-gates'

async def notify_call(history, row, phase):
    if not row.get('station') or phase not in ('ringing', 'answered', 'ended'):
        return
    async with history.notification_lock:
        # A queued start must not resurrect a call already answered or ended.
        if phase == 'ringing' and (row.get('answered_at') or row.get('ended_at')):
            return
        recipients = set()
        for floor in row.get('floors', []):
            recipients.update(history.config.get('mobile_notifications', {}).get(floor, []))
        names = {'sw': '@D1_TITLE@', 'ne': '@D2_TITLE@'}
        title = names.get(row['station'], 'Eingang')
        tag = 'jarvis-gate-' + row['id']
        sent = row.setdefault('mobile_notifications_sent', {})
        for service in sorted(recipients):
            if not service.startswith('mobile_app_') or sent.get(service) == phase:
                continue
            if phase == 'answered' or (phase == 'ended' and row.get('answered_at')):
                if sent.get(service) in ('answered', 'ended'):
                    continue
                payload = {'message': 'clear_notification', 'data': {'tag': tag}}
            else:
                missed = phase == 'ended'
                payload = {'title': title,
                    'message': 'Verpasster Anruf – Anrufliste öffnen.' if missed else 'Es klingelt. Livebild und Rufannahme öffnen.',
                    'data': {'tag': tag, 'group': 'jarvis-gates',
                        'channel': 'Jarvis · Verpasste Anrufe' if missed else 'Jarvis · Türklingel',
                        'importance': 'default' if missed else 'high',
                        'priority': 'high', 'ttl': 300 if missed else 0,
                        'timeout': 86400 if missed else 45,
                        'notification_icon': 'mdi:phone-missed' if missed else 'mdi:doorbell-video',
                        'clickAction': URL,
                        'actions': [{'action': 'URI', 'title': 'Anrufliste öffnen' if missed else 'Toransicht öffnen', 'uri': URL}]}}
            try:
                await asyncio.wait_for(history.hass.services.async_call('notify', service, payload, blocking=True), 15)
                sent[service] = phase
            except Exception:
                # Notification failure must never interrupt AMI, recording or calls.
                _LOGGER.warning('Gate notification delivery failed for %s (%s)', service, phase)
