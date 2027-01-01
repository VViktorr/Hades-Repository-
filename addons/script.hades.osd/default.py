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
        run(sys.argv[2] if len(sys.argv)>2 else None); return
    dialog=xbmcgui.Dialog()
    if xbmc.Player().isPlaying():
        dialog.ok(TITLE,'Zatrzymaj odtwarzanie przed zmianą skóry. / Stop playback before editing the skin.')
        return
    a=xbmcaddon.Addon(ADDON)
    own=Path(xbmcvfs.translatePath(a.getAddonInfo('path')))
    profile=Path(xbmcvfs.translatePath(a.getAddonInfo('profile')))
    sid=xbmc.getSkinDir()
    options=['Zainstaluj lub zaktualizuj menu w aktywnej skórze','Przywróć oryginalne pliki aktywnej skóry','Usuń stary skrót Y/F9 (tylko własny)','Dostosuj inną zainstalowaną skórę','Sprawdź możliwość dostosowania wszystkich skórek']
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
        home=Path(xbmcvfs.translatePath('special://home/addons')).resolve()
        adapters=json.loads((own/'resources/adapters.json').read_text(encoding='utf-8'))
        from adaptive import build
        from native_patch import digest, read, safe_path
        def choose_adapter(root,sid):
            candidates=adapters.get(sid,[])
            if not isinstance(candidates,list):candidates=[candidates]
            for candidate in candidates:
                if all(digest(read(safe_path(root,p)))==v['after'] for p,v in candidate['files'].items()) and all(read(safe_path(root,p))==__import__('base64').b64decode(b) for p,b in candidate['assets'].items()):
                    return None
            for candidate in candidates:
                try:plan(root,candidate)
                except ValueError:continue
                return candidate
            return build(root,own/'resources')
        skins=[]
        for p in sorted(home.glob('skin.*')):
            if p.is_dir() and not p.is_symlink() and (p/'addon.xml').is_file():skins.append(p.name)
        if choice in (3,4):
            if choice==4:
                rows=[]
                for name in skins:
                    try:
                        a=choose_adapter(home/name,name)
                        rows.append(name+(': możliwa instalacja' if a else ': przycisk już jest'))
                    except Exception as exc:rows.append(name+': wymaga osobnego adaptera')
                dialog.textviewer(TITLE,'\n'.join(rows) or 'Brak skórek użytkownika.')
                return
            idx=dialog.select('Wybierz zainstalowaną skórę',skins)
            if idx<0:return
            sid=skins[idx]
        skin=xbmcaddon.Addon(sid)
        root=Path(xbmcvfs.translatePath(skin.getAddonInfo('path'))).resolve()
        if root.parent!=home or root.name!=sid:
            dialog.ok(TITLE,'Skóra systemowa jest tylko do odczytu. Nie zmieniono plików. Menu Hades można wywołać podczas filmu przez RunScript(script.hades.osd,menu).')
            return
        backup=profile/(sid+'.menu-1.2.2.json')
        legacy_backup=profile/(sid+'.json')
        if choice==1:
            if not backup.is_file(): backup=profile/(sid+'.menu-1.2.1.json')
            if not backup.is_file(): backup=profile/(sid+'.menu-1.2.json')
            if not backup.is_file(): backup=legacy_backup
            if not backup.is_file(): raise ValueError('No backup for this skin.')
            if not dialog.yesno(TITLE,'Przywrócić oryginalne pliki tej skóry? / Restore original files?'): return
            restore(root,backup)
        else:
            adapter=choose_adapter(root,sid)
            if adapter is None:
                dialog.ok(TITLE,'Przycisk Hades jest już obecny.');return
            if not dialog.yesno(TITLE,'Dodać natywny przycisk do OSD tej skóry? Zostanie utworzona kopia zapasowa. / Install native OSD button with backup?'): return
            if xbmc.Player().isPlaying(): raise ValueError('Stop playback first.')
            apply(root,adapter,backup)
        dialog.ok(TITLE,'Gotowe. Zmiany będą widoczne po przeładowaniu skóry.')
        if sid==xbmc.getSkinDir():xbmc.executebuiltin('ReloadSkin()')
    except Exception as exc:
        xbmc.log(TITLE+': '+str(exc),xbmc.LOGERROR)
        dialog.ok(TITLE,str(exc)+'\nNieznane pliki nie są nadpisywane. / Unknown files are not overwritten.')
if __name__=='__main__': main()
