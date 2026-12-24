"""Validate private Asterisk spool; no caller-controlled paths or public media URLs."""
import json
import re
import time
import wave
from pathlib import Path

ID = re.compile(r'[0-9]{1,16}\.[0-9]{1,12}\Z')
DESTINATIONS = {'@R1_NUMBER@': ['r1'], '@R2_NUMBER@': ['r2'], '@R3_NUMBER@': ['r3'], '@HOUSE_NUMBER@': ['r1','r2','r3']}

def read_pending(root, now=None):
    now = time.time() if now is None else now
    result = []
    for p in Path(root).glob('*.json'):
        try:
            # Fail closed on untrusted identifiers, symlinks, partial metadata, and bad WAVs.
            if not ID.fullmatch(p.stem) or p.is_symlink() or p.stat().st_size > 2048:
                continue
            m = json.loads(p.read_text())
            if m.get('id') != p.stem or m.get('source') not in ('@D1_NUMBER@','@D2_NUMBER@'):
                continue
            if m.get('destination') not in DESTINATIONS or not ID.fullmatch(m.get('linkedid','')):
                continue
            start, end = float(m['started']), float(m['ended'])
            if not (0 < start <= end <= now + 60 and end-start <= 1200):
                continue
            audio = p.with_suffix('.wav')
            if audio.is_symlink() or audio.stat().st_size > 4_000_000:
                continue
            with wave.open(str(audio)) as w:
                if w.getnchannels()!=1 or w.getsampwidth()!=2 or w.getframerate()!=8000:
                    continue
                duration=w.getnframes()/w.getframerate()
                if not 1 <= duration <= 125:
                    continue
                if len(w.readframes(w.getnframes())) != w.getnframes()*2:
                    continue
            result.append({**m,'started':start,'ended':end,'seconds':duration,'floors':DESTINATIONS[m['destination']]})
        except (OSError,ValueError,TypeError,KeyError,wave.Error,EOFError):
            continue
    return result

def expire_spool(root, now=None):
    """Bound orphaned/empty recordings too; never touch files outside this private spool."""
    now=time.time() if now is None else now
    for p in Path(root).iterdir():
        if p.suffix in {'.json','.wav'} and ID.fullmatch(p.stem) and not p.is_symlink():
            if now-p.stat().st_mtime > 14*86400:
                p.unlink(missing_ok=True)
