"""Optional, explicitly confirmed native Kodi keymap, scoped to the video OSD."""
from pathlib import Path
import os
import tempfile
import xml.etree.ElementTree as ET
import xbmc
import xbmcgui
import xbmcvfs

CONTENT = b'''<?xml version="1.0" encoding="UTF-8"?>
<!-- Hades Universal OSD: optional, explicitly installed shortcut. -->
<keymap><VideoOSD>
  <joystick profile="game.controller.default"><y>RunScript(script.hades.osd)</y></joystick>
  <keyboard><f9>RunScript(script.hades.osd)</f9></keyboard>
</VideoOSD></keymap>
'''

def conflicts(folder, target):
    for f in folder.glob("*.xml"):
        if f == target:
            continue
        try:
            root = ET.parse(f).getroot()
        except (OSError, ET.ParseError):
            return f.name
        for wnd in root:
            if wnd.tag.lower() != "videoosd":
                continue
            for device in wnd:
                if device.tag.lower() in ("joystick", "keyboard"):
                    for key in device:
                        if key.tag.lower() in ("y", "f9"):
                            return f.name
    return None

def configure():
    box = xbmcgui.Dialog()
    folder = Path(xbmcvfs.translatePath("special://profile/keymaps"))
    target = folder / "zz_hades_universal_osd.xml"
    try:
        if target.is_symlink() or (target.exists() and target.read_bytes() != CONTENT):
            box.ok("Hades OSD", "Nie zmieniono istniejącego pliku mapowania.")
            return
        if target.exists():
            if not box.yesno("Hades OSD", "Usunąć wyłącznie skrót Y / F9 Hades OSD?"):
                return
            target.unlink()
        else:
            conflict = conflicts(folder, target)
            if conflict:
                box.ok("Hades OSD", "Istniejące mapowanie może kolidować: " + conflict)
                return
            if not box.yesno("Hades OSD", "Przypisać Y na padzie i F9 TYLKO w OSD filmu? Zastąpi to domyślne działanie tych przycisków w tym jednym oknie."):
                return
            folder.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=folder, delete=False) as f:
                tmp = Path(f.name)
                f.write(CONTENT)
            try:
                # Do not replace an existing user's mapping.
                if target.exists():
                    raise FileExistsError(target)
                os.replace(tmp, target)
            finally:
                if tmp.exists():
                    tmp.unlink()
        xbmc.executebuiltin("Action(ReloadKeymaps)", True)
        box.ok("Hades OSD", "Zmieniono wyłącznie własny skrót. W razie potrzeby uruchom Kodi ponownie.")
    except OSError as exc:
        box.ok("Hades OSD", str(exc))
