"""Passive evdev observer. Never calls EVIOCGRAB or sends Kodi input."""
import os
import sys
import time
import glob
import select
import struct
import json
import fcntl
import traceback
from pathlib import Path
import xbmc
import xbmcgui
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, TRACE, VERSION, write_status, debug

EVENT = struct.Struct('@llHHi')
LIMIT = 8 * 1024 * 1024

def read(path):
    try:
        return Path(path).read_text(errors='replace').strip()
    except OSError:
        return ''

def metadata(path):
    base = Path('/sys/class/input') / Path(path).name / 'device'
    resolved = base.resolve()
    data = {n: read(base / n) for n in ('name', 'phys', 'id/vendor', 'id/product', 'capabilities/key', 'capabilities/abs')}
    data['sysfs'] = str(resolved)
    data['usb_vendor'] = ''
    data['usb_product'] = ''
    for parent in (resolved, *resolved.parents):
        vendor = read(parent / 'idVendor')
        if vendor:
            data['usb_vendor'] = vendor
            data['usb_product'] = read(parent / 'idProduct')
            break
    return data

def is_target(data):
    # All interfaces belonging to a matching physical 8BitDo USB device,
    # including keyboard/mouse interfaces. Other keyboards are not traced.
    if '2dc8' in (data['id/vendor'].lower(), data['usb_vendor'].lower()) or '8bitdo' in data['name'].lower():
        return True
    # Some XInput devices expose a Microsoft-compatible vendor ID.
    # Require gamepad key capabilities, not a generic keyboard.
    try:
        words = data['capabilities/key'].split()
        bits = int(''.join(w.zfill(struct.calcsize('L')*2) for w in words), 16)
        return bool(bits & ((1 << 304) | (1 << 288))) and bool(data['capabilities/abs'].strip('0 '))
    except ValueError:
        return False

def gui():
    result = {}
    for key, func in (
        ('window', lambda: xbmcgui.getCurrentWindowId()),
        ('dialog', lambda: xbmcgui.getCurrentWindowDialogId()),
        ('control', lambda: xbmc.getInfoLabel('System.CurrentControl')),
        ('shutdown', lambda: xbmc.getCondVisibility('Window.IsActive(shutdownmenu)')),
        ('video_menu', lambda: xbmc.getCondVisibility('Window.IsActive(videomenu)')),
        ('osd', lambda: xbmc.getCondVisibility('Window.IsVisible(videoosd)'))):
        try:
            result[key] = func()
        except Exception as exc:
            result[key] = 'unavailable:' + str(exc)
    return result

class Recorder:
    def __init__(self):
        self.opened = {}
        self.failures = {}
        self.catalog = {}
        self.count = 0
        self.last_event = {}
        self.per_device = {}
        self.f = None

    def log(self, kind, **data):
        self.f.write(json.dumps(dict(t=time.time(), mono=time.monotonic(), kind=kind, **data), ensure_ascii=False) + '\n')
        if self.f.tell() > LIMIT:
            self.f.close()
            os.replace(TRACE, str(TRACE)+'.rotated')
            self.f = TRACE.open('a', buffering=1, encoding='utf-8')

    def close_device(self, path, reason):
        fd, _ = self.opened.pop(path)
        os.close(fd)
        self.log('removed', path=path, reason=reason)

    def scan(self):
        paths = set(glob.glob('/dev/input/event*'))
        for p in list(self.opened):
            if p not in paths:
                self.close_device(p, 'disconnected')
        for p in list(self.catalog):
            if p not in paths:
                self.catalog.pop(p)
                self.failures.pop(p, None)
        for p in sorted(paths):
            try:
                data = metadata(p)
                if self.catalog.get(p) != data:
                    self.catalog[p] = data
                    self.log('inventory', path=p, target=is_target(data), **data)
                if p in self.opened:
                    if self.opened[p][1] == data:
                        continue
                    self.close_device(p, 'identity changed')
                if not is_target(data):
                    continue
                try:
                    fd = os.open(p, os.O_RDONLY | os.O_NONBLOCK)
                    self.opened[p] = (fd, data)
                    self.failures.pop(p, None)
                    self.log('device', path=p, **data)
                except OSError as exc:
                    if self.failures.get(p) != str(exc):
                        self.failures[p] = str(exc)
                        self.log('open_error', path=p, error=str(exc))
            except Exception as exc:
                self.log('scan_error', path=p, error=str(exc))

    def poll(self):
        fds = {fd: p for p, (fd, _) in self.opened.items()}
        if not fds:
            return False
        ready, _, _ = select.select(list(fds), [], [], .10)
        for fd in ready:
            path = fds[fd]
            try:
                raw = os.read(fd, EVENT.size * 128)
                if not raw:
                    raise OSError('EOF')
                for sec, usec, typ, code, value in EVENT.iter_unpack(raw):
                    if typ == 0 and code == 3:
                        self.log('syn_dropped', path=path)
                    if typ in (1, 2, 3, 4):
                        self.count += 1
                        self.per_device[path] = self.per_device.get(path, 0) + 1
                        self.last_event = dict(path=path, name=self.opened[path][1].get("name"), type=typ, code=code, value=value)
                        self.log('input', path=path, event_time=sec+usec/1e6, type=typ, code=code, value=value)
            except BlockingIOError:
                pass
            except (OSError, ValueError) as exc:
                self.close_device(path, str(exc))
        return True

    def run(self, seconds=0):
        mon = xbmc.Monitor()
        with (ROOT / 'recorder.lock').open('a') as lock:
            try: 
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                debug('already running')
                return
            self.f = TRACE.open('a', buffering=1, encoding='utf-8')
            started = time.monotonic()
            next_scan = next_gui = next_status = 0
            last = None
            self.log('start', version=VERSION, event_size=EVENT.size, kodi=xbmc.getInfoLabel('System.BuildVersion'), duration=seconds)
            debug('recorder started')
            failure = ''
            try:
                write_status(running=True, devices=0, events=0)
                while not mon.abortRequested() and (not seconds or time.monotonic()-started < seconds):
                    now = time.monotonic()
                    if now >= next_scan:
                        self.scan()
                        next_scan = now + 1
                    if now >= next_gui:
                        state = gui()
                        if state != last:
                            self.log('gui', **state)
                            last = state
                        next_gui = now + .10
                    if now >= next_status:
                        write_status(running=True, devices=len(self.opened), events=self.count, errors=self.failures, catalog=self.catalog, opened=list(self.opened), last_event=self.last_event, per_device=self.per_device, uid=os.geteuid())
                        next_status = now + 2
                    if not self.poll():
                        mon.waitForAbort(.10)
            except Exception:
                failure = traceback.format_exc()
                self.log('fatal', error=failure)
                debug(failure, True)
            finally:
                for p in list(self.opened):
                    self.close_device(p, 'stop')
                self.log('stop', events=self.count, error=failure)
                self.f.close()
                write_status(running=False, devices=0, events=self.count, error=failure, errors=self.failures, catalog=self.catalog, last_event=self.last_event, per_device=self.per_device, uid=os.geteuid())

def main():
    try:
        seconds = int(sys.argv[1]) if len(sys.argv)>1 and sys.argv[1].isdigit() else 0
        Recorder().run(seconds)
    except Exception:
        error = traceback.format_exc()
        debug(error, True)
        write_status(running=False, error=error)

if __name__ == '__main__':
    main()
