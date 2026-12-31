import os
import time
import json
import zipfile
import subprocess
import tempfile
import glob
import shutil
from service import metadata, is_target
from pathlib import Path
import xbmc
import xbmcgui
import xbmcvfs
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, VERSION, status, alive

D = xbmcgui.Dialog()

def info():
    s = status()
    state = 'AKTYWNY' if alive(s) else 'NIEAKTYWNY / brak aktualnego sygnału'
    return ('Rejestrator: %s\nUrządzenia: %s · Zdarzenia: %s\n%s' %
            (state, s.get('devices', '?'), s.get('events', '?'), s.get('error', '') or str(s.get('errors',''))))

def export():
    destination = D.browse(0, 'Wybierz folder zapisu ZIP', 'files', '', False, False, '/media/')
    if not destination:
        return
    out = Path(tempfile.mkdtemp(prefix='padtrace-', dir=str(ROOT)))
    path = out / ('Hades-Pad-Trace-'+time.strftime('%Y%m%d-%H%M%S')+'-%03d.zip' % (time.time_ns()%1000))
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('permissions.txt', permissions())
        z.writestr('status-export.txt', 'PadTrace '+VERSION+'\n'+info()+'\n'+json.dumps(status(), ensure_ascii=False))
        for p in ROOT.glob('trace.jsonl*'):
            if p.is_file():
                try: z.write(p, p.name)
                except OSError as exc: z.writestr(p.name+'.error.txt', str(exc))
        for n in ('kodi.log','kodi.old.log'):
            p = Path(xbmcvfs.translatePath('special://logpath/'+n))
            if p.is_file():
                try: z.write(p, n)
                except OSError as exc: z.writestr(n+'.error.txt', str(exc))
        sources = [
            ('input-devices.txt', ['cat','/proc/bus/input/devices']),
            ('usb.txt', ['lsusb']),
            ('usb-tree.txt', ['lsusb','-t']),
            ('journal.txt', ['journalctl','-b','-n','1200','--no-pager'])]
        for n, cmd in sources:
            try:
                result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=4)
                z.writestr(n, result.stdout)
            except Exception as exc:
                z.writestr(n, str(exc))
        profile = Path(xbmcvfs.translatePath('special://profile/'))
        for folder in ('keymaps', 'peripheral_data', 'addon_data/peripheral.joystick'):
            for p in (profile/folder).rglob('*.xml'):
                if p.is_file() and p.stat().st_size < 1024*1024:
                    try: z.write(p, 'profile/'+str(p.relative_to(profile)))
                    except OSError: pass
        for method, params in [
            ('Addons.GetAddonDetails', {'addonid':'peripheral.joystick','properties':['enabled','version']}),
            ('Addons.GetAddonDetails', {'addonid':'service.hades.pad','properties':['enabled','version']})]:
            try:
                raw = xbmc.executeJSONRPC(json.dumps(dict(jsonrpc='2.0',id=1,method=method,params=params)))
                z.writestr(params['addonid']+'.json',raw)
            except Exception: pass
    target = destination.rstrip('/\\') + '/' + path.name
    if not xbmcvfs.copy(str(path), target):
        D.ok('Blad zapisu', 'Kopia lokalna: '+str(path))
        return
    shutil.rmtree(out)
    D.ok('Hades Pad Trace', 'Zapisano: '+target+'\nLogi Kodi moga zawierac prywatne sciezki.')

def permissions():
    lines = ['UID=%s EUID=%s GID=%s groups=%s' % (os.getuid(), os.geteuid(), os.getgid(), os.getgroups())]
    for p in sorted(glob.glob('/dev/input/event*')):
        try:
            data = metadata(p)
            st = os.stat(p)
            line = '%s %s USB=%s:%s target=%s mode=%o uid=%s gid=%s' % (p, data.get('name'), data.get('usb_vendor'), data.get('usb_product'), is_target(data), st.st_mode & 0o777, st.st_uid, st.st_gid)
            try:
                fd = os.open(p, os.O_RDONLY | os.O_NONBLOCK)
                os.close(fd)
                line += ' OPEN OK'
            except OSError as exc:
                line += ' OPEN ERROR: '+str(exc)
            lines.append(line)
        except Exception as exc:
            lines.append(p+' ERROR '+str(exc))
    if len(lines)==1:
        lines.append('Brak /dev/input/event*')
    return '\n'.join(lines)

def live():
    progress = xbmcgui.DialogProgress()
    progress.create('PadTrace - test na zywo', 'Oczekiwanie na zdarzenia')
    start = time.monotonic()
    try:
        while time.monotonic()-start < 30 and not progress.iscanceled():
            s = status()
            progress.update(int((time.monotonic()-start)*100/30), info()+'\n'+str(s.get('last_event', {})))
            xbmc.sleep(250)
    finally:
        progress.close()

def main():
    choice = D.select('Hades Pad Trace 1.0.2', [
        'Stan rejestratora',
        'Uruchom awaryjny test 120 sekund',
        'Eksportuj logi ZIP - wybierz folder', 'Test uprawnien i lista urzadzen', 'Podglad na zywo (30 sekund)'])
    if choice == 0:
        D.textviewer('Hades Pad Trace', info()+'\n'+json.dumps(status(), ensure_ascii=False, indent=2))
    elif choice == 1:
        if alive(status()):
            D.ok('Hades Pad Trace', 'Rejestrator już działa. Zamknij to okno, odtwórz błąd i wyeksportuj logi.')
            return
        path = str(Path(__file__).with_name('service.py'))
        xbmc.executebuiltin('RunScript("%s",120)' % path)
        D.ok('Hades Pad Trace', 'Zlecono uruchomienie. Otwórz status, aby sprawdzić, czy działa. Następnie odtwórz problem i wyeksportuj logi.')
    elif choice == 2:
        export()
    elif choice == 3:
        D.textviewer("Uprawnienia i urzadzenia", permissions())
    elif choice == 4:
        live()

try:
    main()
except Exception as exc:
    D.ok('Hades Pad Trace — błąd', str(exc))
