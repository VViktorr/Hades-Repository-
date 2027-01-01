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
    arg=sys.argv[1] if len(sys.argv)>1 else ''
    if arg in ('menu','open') or (not arg and xbmc.getCondVisibility('Player.HasVideo')):
        from menu import run
        run(); return
    dialog=xbmcgui.Dialog()
    if xbmc.Player().isPlaying():
        dialog.ok(TITLE,'Zatrzymaj odtwarzanie przed zmianą skóry. / Stop playback before editing the skin.')
        return
    a=xbmcaddon.Addon(ADDON)
    own=Path(xbmcvfs.translatePath(a.getAddonInfo('path')))
    profile=Path(xbmcvfs.translatePath(a.getAddonInfo('profile')))
    sid=xbmc.getSkinDir()
    options=['Zainstaluj lub zaktualizuj menu Hades / Install or update menu','Przywróć oryginalną skórę / Restore','Usuń stary skrót Y/F9 (tylko własny) / Remove old shortcut']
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
            dialog.ok(TITLE,'Brak adaptera przycisku dla '+sid+'. Menu podczas odtwarzania: RunScript(script.hades.osd,menu). Nie zmieniono plików.');return
        skin=xbmcaddon.Addon(sid)
        root=Path(xbmcvfs.translatePath(skin.getAddonInfo('path'))).resolve()
        home=Path(xbmcvfs.translatePath('special://home/addons')).resolve()
        if root.parent!=home:
            raise ValueError('Only writable user-installed skins are supported; system skins are untouched.')
        backup=profile/(sid+'.menu-1.2.1.json')
        legacy_backup=profile/(sid+'.json')
        if choice==1:
            if not backup.is_file(): backup=profile/(sid+'.menu-1.2.json')
            if not backup.is_file(): backup=legacy_backup
            if not backup.is_file(): raise ValueError('No backup for this skin.')
            if not dialog.yesno(TITLE,'Przywrócić oryginalne pliki tej skóry? / Restore original files?'): return
            restore(root,backup)
        else:
            from native_patch import digest, read, safe_path
            version=skin.getAddonInfo('version')
            candidates=adapter if isinstance(adapter,list) else [adapter]
            if any(all(digest(read(safe_path(root,p)))==v['after'] for p,v in candidate['files'].items()) and all(read(safe_path(root,p))==__import__('base64').b64decode(b) for p,b in candidate['assets'].items()) for candidate in candidates):
                dialog.ok(TITLE,'Nowe menu Hades jest już zainstalowane. / New Hades menu is already installed.'); return
            for candidate in candidates:
                try: plan(root,candidate)
                except ValueError: continue
                adapter=candidate; break
            else: raise ValueError('Nieznane pliki OSD: '+sid+' '+version+'. Menu nadal dostępne podczas filmu; użyj zgodnego ZIP skóry.')
            if not dialog.yesno(TITLE,'Dodać natywny przycisk do OSD tej skóry? Zostanie utworzona kopia zapasowa. / Install native OSD button with backup?'): return
            if xbmc.Player().isPlaying(): raise ValueError('Stop playback first.')
            apply(root,adapter,backup)
        dialog.ok(TITLE,'Gotowe. Skóra zostanie przeładowana. / Done. The skin will reload.')
        xbmc.executebuiltin('ReloadSkin()')
    except Exception as exc:
        xbmc.log(TITLE+': '+str(exc),xbmc.LOGERROR)
        dialog.ok(TITLE,str(exc)+'\nNieznane pliki nie są nadpisywane. / Unknown files are not overwritten.')
if __name__=='__main__': main()
