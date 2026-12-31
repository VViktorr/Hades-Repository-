"""Small Kodi-native action overlay. Never grabs input or edits Kodi's hardware maps on startup."""
import contextlib
import fcntl
import json
import os
import shutil
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path
import xbmc
import xbmcvfs

VERSION = '2.3.6'
ROOT = Path(xbmcvfs.translatePath('special://profile/addon_data/service.hades.pad'))
KEYMAPS = Path(xbmcvfs.translatePath('special://profile/keymaps'))
PROFILE = KEYMAPS.parent
TARGET = KEYMAPS / 'zz_hades_pad_native.xml'
MODE = ROOT / 'mode.txt'
OPTIONS = ROOT / 'hades-options.json'
LEGACY_NATIVE = Path('/storage/.config/hades-pad-native.flag')
PERIPHERAL = PROFILE / 'addon_data' / 'peripheral.joystick'
MODES = ('hades', 'native', 'off')
LABEL = {'hades': 'Hades Pad', 'native': 'Kodi natywny', 'off': 'Wyłączony'}
DEFAULTS = {'a_osd': True, 'right_volume': True, 'analog_seek': True}

def log(message, error=False):
    xbmc.log('HadesPad ' + VERSION + ': ' + str(message),
             xbmc.LOGERROR if error else xbmc.LOGINFO)

def atomic(path, data):
    if path.is_symlink():
        raise OSError('Odmowa zapisu przez dowiązanie: ' + str(path))
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=str(path.parent))
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)

@contextlib.contextmanager
def locked():
    ROOT.mkdir(parents=True, exist_ok=True)
    with (ROOT / 'operation.lock').open('a') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)

def mode():
    if MODE.is_file():
        value = MODE.read_text(encoding='ascii').strip()
        if value in MODES:
            return value
    # Fresh installations start safely with the working native Kodi profile.
    return 'native'

def options():
    try:
        value = json.loads(OPTIONS.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return dict(DEFAULTS)
    if not isinstance(value, dict):
        return dict(DEFAULTS)
    return {key: value[key] if type(value.get(key)) is bool else default
            for key, default in DEFAULTS.items()}

def build_map(opts):
    # Only fullscreen movie playback. Never override Global, ShutdownMenu,
    # native controller configuration, VideoMenu, VideoOSD or addon dialogs.
    keymap = ET.Element('keymap')
    video = ET.SubElement(keymap, 'FullscreenVideo')
    joy = ET.SubElement(video, 'joystick', {'profile': 'game.controller.default'})
    ET.SubElement(joy, 'a').text = 'OSD' if opts['a_osd'] else 'Pause'
    ET.SubElement(joy, 'x').text = 'OSD'
    if opts['right_volume']:
        for direction, action in (('up', 'VolumeUp'), ('down', 'VolumeDown'),
                                  ('left', 'VolumeDown'), ('right', 'VolumeUp')):
            ET.SubElement(joy, 'rightstick', {'direction': direction}).text = action
    if opts['analog_seek']:
        for direction, action in (('left', 'AnalogSeekBack'), ('right', 'AnalogSeekForward')):
            ET.SubElement(joy, 'leftstick', {'direction': direction}).text = action
        ET.SubElement(joy, 'lefttrigger').text = 'AnalogRewind'
        ET.SubElement(joy, 'righttrigger').text = 'AnalogFastForward'
    ET.indent(keymap, space='  ') if hasattr(ET, 'indent') else None
    return (b'<?xml version="1.0" encoding="UTF-8"?>\n'
            b'<!-- Hades Pad 2.3.6: managed playback action overlay only. -->\n'
            + ET.tostring(keymap, encoding='utf-8') + b'\n')

def backup(path):
    dest = ROOT / 'backups' / str(time.time_ns()) / path.name
    dest.parent.mkdir(parents=True, exist_ok=False)
    shutil.copy2(path, dest)
    return dest

def disable_legacy():
    # Keep the older injector disabled in ALL modes. Kodi joystick stays enabled.
    LEGACY_NATIVE.parent.mkdir(parents=True, exist_ok=True)
    LEGACY_NATIVE.touch(exist_ok=True)

def log_position():
    try:
        p = Path(xbmcvfs.translatePath('special://logpath/kodi.log'))
        s = p.stat()
        return p, s.st_ino, s.st_size
    except OSError:
        return None

def reload_keymaps(expect_hades):
    pos = log_position()
    # ReloadKeymaps is a Kodi action, not the bare builtin used in 2.3.5.
    try:
        xbmc.executebuiltin('Action(ReloadKeymaps)', True)
    except Exception as exc:
        log('Nie udało się przeładować: ' + str(exc), True)
        return 'restart'
    if not pos:
        return 'requested'
    # Best-effort proof that the active Kodi instance read the new XML.
    # No blocking wait or polling loop: delayed log writes simply remain unconfirmed.
    try:
        p, inode, offset = pos
        s = p.stat()
        if s.st_ino != inode or s.st_size < offset:
            return 'requested'
        with p.open('rb') as f:
            f.seek(max(offset, s.st_size - 65536))
            text = f.read().decode('utf-8', 'replace').lower()
        load_lines = [line for line in text.splitlines() if 'loading ' in line and 'keymaps/' in line]
        if expect_hades:
            if any(TARGET.name.lower() in line for line in load_lines):
                return 'confirmed'
        elif load_lines and not any(TARGET.name.lower() in line for line in load_lines):
            return 'confirmed'
    except OSError:
        pass
    return 'requested'

def _snapshot(path):
    if path.is_symlink():
        raise OSError('Dowiązanie nie jest obsługiwane: ' + str(path))
    return path.read_bytes() if path.exists() else None

def _restore(path, data):
    if data is None:
        if path.exists():
            path.unlink()
    else:
        atomic(path, data)

def _apply(value, opts=None, reload=True, force_reload=False):
    if value not in MODES:
        raise ValueError('Nieznany tryb: ' + str(value))
    opts = options() if opts is None else opts
    if set(opts) != set(DEFAULTS) or any(type(v) is not bool for v in opts.values()):
        raise ValueError('Niepoprawne opcje profilu')
    previous = {p: _snapshot(p) for p in (TARGET, MODE, OPTIONS)}
    wanted = build_map(opts) if value == 'hades' else None
    changed = previous[TARGET] != wanted
    disable_legacy()
    try:
        if changed:
            if previous[TARGET] is not None:
                backup(TARGET)
            _restore(TARGET, wanted)
        desired_mode = value.encode('ascii')
        if previous[MODE] != desired_mode:
            atomic(MODE, desired_mode)
        # Keep playback options when switching to native or OFF.
        if opts != options():
            atomic(OPTIONS, json.dumps(opts, sort_keys=True).encode('utf-8'))
        if _snapshot(TARGET) != wanted or mode() != value or options() != opts:
            raise OSError('Weryfikacja zapisu nie powiodła się')
    except Exception:
        for path, data in previous.items():
            if _snapshot(path) != data:
                _restore(path, data)
        raise
    result = ('unchanged' if not (changed or force_reload) else
              reload_keymaps(value == 'hades') if reload else 'restart')
    log('tryb=' + value + '; nakładka=' + str(TARGET.is_file()) + '; reload=' + result)
    return {'mode': value, 'changed': changed, 'reload': result}

def apply(value=None, opts=None, force_reload=False):
    with locked():
        return _apply(value or mode(), opts, force_reload=force_reload)

def startup():
    with locked():
        value = mode()
        # OFF leaves Kodi alone. If a stale owned overlay survived an interruption,
        # remove it with a backup. Never re-enable an injector.
        if value == 'off' and not TARGET.exists():
            log('OFF: bez zmian')
            return {'mode': value, 'changed': False, 'reload': 'unchanged'}
        return _apply(value)

def status():
    value = mode()
    opts = options()
    expected = build_map(opts) if value == 'hades' else None
    try:
        actual = _snapshot(TARGET)
        verified = actual == expected
    except OSError:
        verified = False
    lines = ['Wybrany tryb: ' + LABEL[value],
             'Nakładka Hades: ' + ('obecna' if TARGET.is_file() else 'brak'),
             'Plik zgodny z trybem: ' + ('TAK' if verified else 'NIE'),
             'Stary injector zablokowany: ' + ('TAK' if LEGACY_NATIVE.exists() else 'NIE'),
             'Profil: ' + str(PROFILE),
             '', 'Opcje filmów:',
             'A: ' + ('OSD' if opts['a_osd'] else 'Pauza'),
             'X: OSD',
             'Prawy analog: ' + ('Głośność' if opts['right_volume'] else 'Kodi'),
             'Przewijanie: ' + ('Analogowe' if opts['analog_seek'] else 'Kodi'),
             '', 'Mapowania XML:']
    lines.extend(p.name for p in sorted(KEYMAPS.glob('*.xml')))
    lines.append('\nUrządzenia wejścia:')
    for p in sorted(Path('/sys/class/input').glob('event*')):
        try:
            d = p / 'device'
            name = (d / 'name').read_text().strip()
            ids = (d / 'id/vendor').read_text().strip() + ':' + (d / 'id/product').read_text().strip()
            if ids.lower().startswith('2dc8:'):
                lines.append(p.name + ' ' + name + ' ' + ids)
        except OSError:
            pass
    return '\n'.join(lines)

def safe_profile_file(p):
    return p.is_file() and not p.is_symlink() and PROFILE.resolve() in p.resolve().parents

def reset_candidates(level):
    if level not in ('hades', '8bitdo', 'controllers', 'full'):
        raise ValueError(level)
    own = [TARGET] + list(KEYMAPS.glob('*hades*pad*.xml'))
    paths = own
    maps = PERIPHERAL / 'resources' / 'buttonmaps'
    # Older addon releases used buttonmaps without resources/; check both.
    trees = [maps, PERIPHERAL / 'buttonmaps']
    if level in ('8bitdo', 'controllers', 'full'):
        for tree in trees:
            for p in tree.rglob('*.xml'):
                if level != '8bitdo' or ('8bitdo' in p.name.lower() or '2dc8' in p.name.lower()):
                    paths.append(p)
    if level == 'full':
        paths += list(KEYMAPS.glob('*.xml'))
    return sorted(set(p for p in paths if safe_profile_file(p)))

def reset(level):
    with locked():
        paths = reset_candidates(level)
        dest = ROOT / 'reset_backups' / str(time.time_ns())
        dest.mkdir(parents=True)
        for p in paths:
            out = dest / 'profile' / p.relative_to(PROFILE)
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, out)
        atomic(dest / 'mode.txt', mode().encode('ascii'))
        atomic(dest / 'options.json', json.dumps(options(), sort_keys=True).encode('utf-8'))
        (dest / 'complete.flag').touch()
        # Disable the overlay first. Only the explicit confirmed list is removed.
        _apply('off', reload=False)
        for p in paths:
            if p.exists():
                p.unlink()
        reload_keymaps(False)
        log('reset ' + level + '; pliki=' + str(len(paths)))
        return len(paths), dest

def reset_backups():
    return sorted((p for p in (ROOT / 'reset_backups').glob('*')
                   if p.is_dir() and not p.is_symlink() and (p / 'complete.flag').is_file()),
                  reverse=True)

def restore_reset(dest):
    with locked():
        if dest not in reset_backups():
            raise ValueError('Nieprawidłowa kopia')
        value = (dest / 'mode.txt').read_text(encoding='ascii').strip()
        if value not in MODES:
            raise ValueError('Nieprawidłowy tryb kopii')
        opts = options()
        if (dest / 'options.json').is_file():
            opts = json.loads((dest / 'options.json').read_text(encoding='utf-8'))
            if set(opts) != set(DEFAULTS) or any(type(v) is not bool for v in opts.values()):
                raise ValueError('Nieprawidłowe opcje kopii')
        sources = list((dest / 'profile').rglob('*.xml'))
        files = []
        for p in sources:
            if p.is_symlink():
                raise ValueError('Dowiązanie w kopii')
            target = PROFILE / p.relative_to(dest / 'profile')
            if target == TARGET:
                continue  # Regenerate only using this version's safe overlay.
            if PROFILE.resolve() not in target.resolve().parents or target.is_symlink():
                raise ValueError('Nieprawidłowa ścieżka')
            if not (target.parent == KEYMAPS or PERIPHERAL.resolve() in target.resolve().parents):
                raise ValueError('Kopia spoza obsługiwanych mapowań')
            files.append((p, target))
        for p, target in files:
            if target.exists():
                backup(target)
            atomic(target, p.read_bytes())
        _apply(value, opts, force_reload=True)
        log('przywrócono kopię; pliki=' + str(len(files)))
        return len(files)
