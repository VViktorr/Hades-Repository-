"""User-confirmed offline installation, with restart and post-restart verification."""
import json
import fcntl
import os
from pathlib import Path
import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs
from installer import prepare, commit, rollback, version_compare, write_json

TITLE='Hades – Aeon MQ9 Setup'
SKIN='skin.aeonmq9.piers.mod'

def rpc(method,params=None):
    out=json.loads(xbmc.executeJSONRPC(json.dumps({'jsonrpc':'2.0','id':1,'method':method,'params':params or {}})))
    if 'error' in out:raise RuntimeError(str(out['error']))
    return out['result']

def paths():
    addon=xbmcaddon.Addon()
    return (Path(xbmcvfs.translatePath(addon.getAddonInfo('path')))/'payload',
            Path(xbmcvfs.translatePath('special://home/addons')).resolve(),
            Path(xbmcvfs.translatePath('special://xbmc/addons')).resolve(),
            Path(xbmcvfs.translatePath(addon.getAddonInfo('profile'))).resolve())

def finalize(automatic=False):
    payload,home,system,profile=paths()
    pending=profile/'pending.json'
    if not pending.exists():return False
    j=json.loads(pending.read_text())
    dialog=xbmcgui.Dialog()
    if j['pid']==os.getpid():
        if not automatic:dialog.ok(TITLE,'Uruchom Kodi ponownie, aby dokończyć instalację.')
        return True
    if j['phase']!='restart':
        rollback(home,profile)
        dialog.ok(TITLE,'Przywrócono przerwaną instalację. Uruchom Kodi ponownie i spróbuj jeszcze raz.')
        return True
    changes,ordered=prepare(payload,home,system)
    if changes:raise RuntimeError('Po restarcie brakuje plików. Nie włączono skóry.')
    xbmc.executebuiltin('UpdateLocalAddons', True)
    for ident in ordered:
        if xbmc.Monitor().abortRequested():return True
        details=rpc('Addons.GetAddonDetails',{'addonid':ident,'properties':['enabled','version']})['addon']
        if not details['enabled']:
            rpc('Addons.SetAddonEnabled',{'addonid':ident,'enabled':True})
        if not rpc('Addons.GetAddonDetails',{'addonid':ident,'properties':['enabled']})['addon']['enabled']:
            raise RuntimeError('Kodi nie włączył: '+ident)
    # Verify the actual runtime Pillow, not a fake metadata-only addon.
    from PIL import Image
    Image.new('RGB',(1,1))
    write_json(profile/'last-success.json',j)
    pending.unlink()
    if SKIN in ordered:
        dialog.ok(TITLE,'Skóra i wszystkie zależności gotowe. W Ustawienia → Interfejs → Skóra wybierz Aeon MQ9 Hades.')
    else:dialog.ok(TITLE,'Wszystkie zależności Aeon MQ9 zostały sprawdzone i włączone.')
    return True

def run(automatic=False):
    dialog=xbmcgui.Dialog()
    try:
        if finalize(automatic) or automatic:return
        payload,home,system,profile=paths()
        if xbmc.Player().isPlaying():
            dialog.ok(TITLE,'Zatrzymaj odtwarzanie przed instalacją.');return
        if xbmc.getSkinDir()==SKIN:
            dialog.ok(TITLE,'Przełącz skórę na domyślną (np. Estuary lub Hades) przed aktualizacją Aeon.');return
        # Diagnostic before any write.
        from PIL import Image
        Image.new('RGB',(1,1))
        progress=xbmcgui.DialogProgress()
        progress.create(TITLE,'Sprawdzanie pakietów i zależności')
        def update(n,total,ident):
            if progress.iscanceled() or xbmc.Monitor().abortRequested():raise InterruptedError('Anulowano')
            progress.update(int(100*n/max(total,1)),ident)
        try:changes,ordered=prepare(payload,home,system,update)
        finally:progress.close()
        if not dialog.yesno(TITLE,f'Pakiet: {len(ordered)} dodatków. Do instalacji/aktualizacji: {len(changes)}. Nowsze wersje pozostaną.\nZapiszę kopie poprzednich katalogów. Po instalacji uruchom Kodi ponownie. Kontynuować?'):
            return
        if xbmc.Player().isPlaying() or xbmc.getSkinDir()==SKIN:return
        progress.create(TITLE,'Przygotowywanie plików')
        try:commit(changes,ordered,home,profile,update)
        finally:progress.close()
        dialog.ok(TITLE,'Pliki przygotowane. Uruchom Kodi ponownie. Instalator automatycznie włączy dodatki po restarcie; jeśli nie, uruchom go ponownie z Programów.')
    except InterruptedError:
        dialog.notification(TITLE,'Anulowano',xbmcgui.NOTIFICATION_INFO)
    except Exception as exc:
        xbmc.log(TITLE+': '+str(exc),xbmc.LOGERROR)
        dialog.ok(TITLE,'Nie ukończono instalacji: '+str(exc))
def main(automatic=False):
    _,_,_,profile=paths()
    profile.mkdir(parents=True,exist_ok=True)
    with (profile/'operation.lock').open('a') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            if not automatic:xbmcgui.Dialog().ok(TITLE,'Instalator już pracuje.')
            return
        run(automatic)
if __name__=='__main__':main()
