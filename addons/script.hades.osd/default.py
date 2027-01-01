"""Explicit, idle-only installer for tested skin file versions."""
import json
from pathlib import Path
import sys
import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs
from native_patch import apply, restore, plan

ADDON='script.hades.osd'
TITLE='Hades Native OSD'
LEGACY=b'''<?xml version="1.0" encoding="UTF-8"?>
<!-- Hades Universal OSD: optional, explicitly installed shortcut. -->
<keymap><VideoOSD>
  <joystick profile="game.controller.default"><y>RunScript(script.hades.osd)</y></joystick>
  <keyboard><f9>RunScript(script.hades.osd)</f9></keyboard>
</VideoOSD></keymap>
'''
def main():
    if len(sys.argv)>1 and sys.argv[1]=='auto': return  # Ignore legacy service invocation during upgrade.
    dialog=xbmcgui.Dialog()
    if xbmc.Player().isPlaying():
        dialog.ok(TITLE,'Zatrzymaj odtwarzanie przed zmianą skóry. / Stop playback before editing the skin.')
        return
    a=xbmcaddon.Addon(ADDON)
    own=Path(xbmcvfs.translatePath(a.getAddonInfo('path')))
    profile=Path(xbmcvfs.translatePath(a.getAddonInfo('profile')))
    sid=xbmc.getSkinDir()
    options=['Dodaj przycisk Hades / Install button','Przywróć oryginalną skórę / Restore','Usuń stary skrót Y/F9 (tylko własny) / Remove old shortcut']
    choice=dialog.select(TITLE,options)
    if choice<0: return
    try:
        if xbmc.Player().isPlaying(): raise ValueError('Stop playback first.')
        if choice==2:
            p=Path(xbmcvfs.translatePath('special://profile/keymaps/zz_hades_universal_osd.xml'))
            if p.is_symlink() or not p.is_file() or p.read_bytes()!=LEGACY:
                dialog.ok(TITLE,'Brak własnego, niezmienionego skrótu. / No exact legacy shortcut.');return
            if dialog.yesno(TITLE,'Usunąć wyłącznie stary skrót Hades Y/F9? / Remove only the legacy Hades shortcut?'):
                if p.read_bytes()!=LEGACY: raise ValueError('Shortcut changed')
                p.unlink(); xbmc.executebuiltin('Action(ReloadKeymaps)',True)
            return
        adapters=json.loads((own/'resources/adapters.json').read_text(encoding='utf-8'))
        adapter=adapters.get(sid)
        if not adapter:
            dialog.ok(TITLE,'Ta skóra nie ma zweryfikowanego adaptera. Nic nie zmieniono. / No verified adapter for this skin.');return
        skin=xbmcaddon.Addon(sid)
        root=Path(xbmcvfs.translatePath(skin.getAddonInfo('path'))).resolve()
        home=Path(xbmcvfs.translatePath('special://home/addons')).resolve()
        if root.parent!=home:
            raise ValueError('Only writable user-installed skins are supported; system skins are untouched.')
        backup=profile/(sid+'.json')
        if choice==1:
            if not backup.is_file(): raise ValueError('No backup for this skin.')
            if not dialog.yesno(TITLE,'Przywrócić oryginalne pliki tej skóry? / Restore original files?'): return
            restore(root,backup)
        else:
            if skin.getAddonInfo('version')!=adapter['version']:
                raise ValueError('Unsupported version. Use the Hades .2 skin ZIP or a supported upstream version.')
            plan(root,adapter)
            if not dialog.yesno(TITLE,'Dodać natywny przycisk do OSD tej skóry? Zostanie utworzona kopia zapasowa. / Install native OSD button with backup?'): return
            if xbmc.Player().isPlaying(): raise ValueError('Stop playback first.')
            apply(root,adapter,backup)
        dialog.ok(TITLE,'Gotowe. Skóra zostanie przeładowana. / Done. The skin will reload.')
        xbmc.executebuiltin('ReloadSkin()')
    except Exception as exc:
        xbmc.log(TITLE+': '+str(exc),xbmc.LOGERROR)
        dialog.ok(TITLE,str(exc)+'\nNieznane pliki nie są nadpisywane. / Unknown files are not overwritten.')
if __name__=='__main__': main()
