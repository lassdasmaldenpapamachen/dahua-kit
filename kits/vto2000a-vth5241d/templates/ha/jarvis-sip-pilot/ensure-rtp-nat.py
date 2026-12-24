"""Preserve Asterisk's UDP source ports across the Tailscale addon's blanket DNAT."""
import fcntl
import json
from pathlib import Path
import subprocess
import sys

SCRIPT = '/config/jarvis-sip-pilot/ensure-rtp-nat.py'
CRON = '* * * * * python3 ' + SCRIPT + ' 2>&1 | logger -t jarvis-rtp-nat'
RULE = ['-i', 'tailscale0', '-d', '@TAILNET_IP@/32', '-p', 'udp', '--dport', '10000:10199',
        '-m', 'comment', '--comment', 'jarvis-rtp-preserve-port', '-j', 'RETURN']


def run(args, **kwargs):
    return subprocess.run(args, text=True, capture_output=True, timeout=15, **kwargs)


def ensure_rule():
    addresses = run(['ip', '-j', '-4', 'addr', 'show', 'dev', 'tailscale0'])
    if addresses.returncode:
        return  # Tailscale may start later; cron retries once a minute.
    local = [a['local'] for link in json.loads(addresses.stdout) for a in link.get('addr_info', [])]
    if '@TAILNET_IP@' not in local:
        raise RuntimeError('Jarvis Tailscale address changed; review RTP NAT configuration')
    # Security review: this changes NAT only, scoped to the existing RTP range
    # on tailscale0. Filter rules, tailnet authorization and public ports stay intact.
    # Revalidate this scope if Asterisk's RTP range or Jarvis's address changes.
    check = run(['iptables', '-w', '5', '-t', 'nat', '-C', 'PREROUTING', *RULE])
    if check.returncode == 0:
        return
    if check.returncode != 1:
        raise RuntimeError(check.stderr.strip())
    result = run(['iptables', '-w', '5', '-t', 'nat', '-I', 'PREROUTING', '1', *RULE])
    if result.returncode:
        raise RuntimeError(result.stderr.strip())
    print('Installed Tailscale RTP port-preservation rule')


def install_cron():
    current = run(['crontab', '-l'])
    if current.returncode and 'no crontab' not in current.stderr.lower():
        raise RuntimeError(current.stderr.strip())
    if CRON not in current.stdout.splitlines():
        installed = run(['crontab', '-'], input=current.stdout.rstrip() + '\n' + CRON + '\n')
        if installed.returncode:
            raise RuntimeError(installed.stderr.strip())
    if run(['pgrep', '-x', 'crond']).returncode:
        started = run(['crond'])
        if started.returncode:
            raise RuntimeError(started.stderr.strip())


if __name__ == '__main__':
    try:
        with Path('/run/jarvis-rtp-nat.lock').open('w') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if sys.argv[1:] == ['--install']:
                install_cron()
            elif sys.argv[1:]:
                raise ValueError('Only --install or no arguments supported')
            ensure_rule()
    except Exception as error:
        print('Jarvis RTP NAT: ' + str(error), file=sys.stderr)
        sys.exit(1)
