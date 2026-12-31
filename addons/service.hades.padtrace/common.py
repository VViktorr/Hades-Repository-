import os
import time
import json
import tempfile
from pathlib import Path
import xbmc
import xbmcvfs

ROOT = Path(xbmcvfs.translatePath('special://profile/addon_data/service.hades.padtrace'))
ROOT.mkdir(parents=True, exist_ok=True)
STATUS = ROOT / 'status.json'
TRACE = ROOT / 'trace.jsonl'
VERSION = '1.0.2'

def write_status(**data):
    fd, name = tempfile.mkstemp(prefix='status-', dir=str(ROOT))
    try:
        with os.fdopen(fd, 'w') as f:
            json.dump(dict(version=VERSION, time=time.time(), **data), f)
        os.replace(name, STATUS)
    finally:
        if os.path.exists(name):
            os.unlink(name)

def status():
    try:
        return json.loads(STATUS.read_text())
    except (OSError, ValueError):
        return {}

def alive(s):
    return s.get('running') and 0 <= time.time()-s.get('time',0) < 10

def debug(s, error=False):
    xbmc.log('HadesPadTrace ' + str(s), xbmc.LOGERROR if error else xbmc.LOGINFO)
