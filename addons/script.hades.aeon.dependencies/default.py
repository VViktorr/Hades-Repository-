"""Explicit, rollbackable migration of verified Aeon MQ9 files; no service or input capture."""
import json
from pathlib import Path
import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs
from native_patch import apply, restore, plan, digest, read, safe_path

SKIN='skin.aeonmq9.piers.mod'
TITLE='Hades – Aeon MQ9 Dependencies'
def main():
    dialog=xbmcgui.Dialog()
    addon=xbmcaddon.Addon()
    if xbmc.Player().isPlaying():
        dialog.ok(TITLE,'Zatrzymaj odtwarzanie przed aktualizacją skóry.')
        return
    try:
        try:
            skin=xbmcaddon.Addon(SKIN)
        except RuntimeError:
            dialog.ok(TITLE,'Zależności są zainstalowane. Najpierw zainstaluj skórę Aeon MQ9 Hades.')
            return
        path=Path(xbmcvfs.translatePath(skin.getAddonInfo('path'))).resolve()
        home=Path(xbmcvfs.translatePath('special://home/addons')).resolve()
        if path.parent!=home or path.name!=SKIN:
            raise ValueError('Nie można modyfikować skóry systemowej.')
        profile=Path(xbmcvfs.translatePath(addon.getAddonInfo('profile')))
        backup=profile/'aeon-dependencies-1.1.json'
        choice=dialog.select(TITLE,['Aktualizuj skórę do Hades .5','Przywróć poprzednie pliki skóry'])
        if choice<0:return
        if xbmc.Player().isPlaying():return
        if choice==1:
            if not backup.is_file():
                dialog.ok(TITLE,'Brak kopii zapasowej instalatora.')
                return
            if dialog.yesno(TITLE,'Przywrócić poprzednie pliki Aeon MQ9? Nie usuwa zainstalowanych zależności.'):
                restore(path,backup)
                dialog.ok(TITLE,'Przywrócono pliki. Uruchom Kodi ponownie.')
            return
        data=json.loads((Path(__file__).parent/'adapters.json').read_text())
        if not all(digest(read(safe_path(path,n)))==v for n,v in data['osd'].items()):
            dialog.ok(TITLE,'Najpierw zainstaluj poprawkę Hades Native OSD 1.2.1 z dodatku Programy; następnie wróć tutaj. Nie zmieniono plików.')
            return
        if any(all(digest(read(safe_path(path,n)))==v['after'] for n,v in a['files'].items()) for a in data['adapters']):
            dialog.ok(TITLE,'Aeon MQ9 Hades .5 jest już zaktualizowany.')
            return
        for a in data['adapters']:
            try:plan(path,a)
            except ValueError:continue
            if dialog.yesno(TITLE,'Zastąpić Library Editor przez Metadata Editor 3.0.3 i podnieść wersje zależności? Powstanie kopia zapasowa.'):
                if xbmc.Player().isPlaying():return
                apply(path,a,backup)
                dialog.ok(TITLE,'Gotowe. Uruchom Kodi ponownie, aby wczytać nową wersję skóry.')
            return
        raise ValueError('Nieznane lub zmodyfikowane pliki Aeon. Aktualizacja automatyczna nie została zastosowana.')
    except Exception as exc:
        xbmc.log(TITLE+': '+str(exc),xbmc.LOGERROR)
        dialog.ok(TITLE,str(exc))
if __name__=='__main__':main()
