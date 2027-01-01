"""One modal selection in the active skin; no input listener or background service."""
import xbmc
import xbmcgui
import xbmcvfs

VIDEO='Player.HasVideo + !VideoPlayer.HasMenu'
API='String.IsEqual(Window(Home).Property(hades.info.api),1)'
STATE='!String.IsEmpty(Window(Home).Property(hades.play.state))'
def fallback(name):
    return xbmcvfs.exists('special://xbmc/system/hades/overlays/'+name)
def available():
    return xbmc.getCondVisibility(VIDEO) and (xbmc.getCondVisibility(API) or xbmc.getCondVisibility(STATE) or fallback('DialogHadesPlayerInfo.xml') or fallback('DialogHadesFilm.xml'))

def run(focus_id=None):
    if not available():
        xbmcgui.Dialog().notification('Hades','Funkcje Hades wymagają odtwarzania filmu w Hades / Play a video in Hades')
        return
    pl=xbmc.getLanguage(xbmc.ISO_639_1).lower().startswith('pl')
    def tr(p,e):return p if pl else e
    def choose(title,options):
        return xbmcgui.Dialog().select(title,[label for label,action in options])
    home=xbmcgui.Window(10000)
    guard='hades.osd.menu.open'
    if home.getProperty(guard):return
    home.setProperty(guard,'1')
    osd=xbmc.getCondVisibility('Window.IsVisible(videoosd)')
    ids=[28701,28702]
    if focus_id and str(focus_id).isdigit() and 0<int(focus_id)<1000000:ids.insert(0,int(focus_id))
    focus=next((cid for cid in ids if xbmc.getCondVisibility('Control.HasFocus(%d)'%cid)),None) if osd else None
    selected=False
    def invoke(action):
        nonlocal selected
        if available():
            selected=True
            xbmc.executebuiltin(action)
    def sub(title,options):
        idx=choose(title,options)
        if 0<=idx<len(options):invoke(options[idx][1])
    try:
        if osd:xbmc.executebuiltin('Dialog.Close(videoosd,true)',True)
        rows=[
            (tr('Informacje o odtwarzaczu Hades','Hades player information'),'ActivateWindow(hadesplayerinfo)'),
            (tr('Statystyki odtwarzania','Playback statistics'),'ActivateWindow(hadesplayerinfo,playback)'),
            (tr('Ustawienia obrazu','Picture settings'),'picture'),
            (tr('Analizator obrazu','Picture analyzer'),'scopes'),
            (tr('Miniaturowy pasek informacji','Mini information line'),'PlayerControl(HadesMiniLine)'),
            (tr('Udostępnij informacje o filmie / QR','Share playback information / QR'),'PlayerControl(HadesSharePlayback)')]
        if xbmc.getCondVisibility('System.AddonIsEnabled(script.hades.ppi.window)'):
            rows.insert(1,(tr('Hades PPI – panel rozszerzony','Hades PPI – extended panel'),'RunScript(script.hades.ppi.window)'))
        # 3.1 supplies this fallback window; do not offer undocumented actions on 3.0.
        film=fallback('DialogHadesFilm.xml')
        if film:rows.insert(2,(tr('Ustawienia filmu – obraz, dźwięk, napisy','Film settings – picture, audio, subtitles'),'film'))
        if home.getProperty('hades.episodes'):
            rows.append((tr('Odcinki serialu','Series episodes'),'ActivateWindow(hadesepisodes)'))
        idx=choose('Hades',rows)
        if not (0<=idx<len(rows)) or not available():return
        action=rows[idx][1]
        if action=='picture':
            items=[]
            if xbmc.getInfoLabel('Player.Process(videodvoutputchoice)'):
                items.append(('Dolby Vision – '+tr('wyjście','output'),'PlayerControl(HadesDVOutput)'))
            items += [(tr('Skalowanie obrazu','Upscaler'),'PlayerControl(HadesUpscaler)'),
                      (tr('Korekta obrazu','Picture remedy'),'PlayerControl(HadesRemedy)'),
                      (tr('Przywróć ustawienia obrazu','Restore picture'),'PlayerControl(HadesRestorePicture)')]
            sub(tr('Hades – obraz','Hades – picture'),items)
        elif action=='scopes':
            items=[(tr('Otwórz analizator','Open analyzer'),'PlayerControl(HadesScopes)')]
            if xbmc.getCondVisibility('System.GetBool(videoplayer.hadesscopes)'):
                items += [
                    (tr('Rozkład światła','Light distribution'),'PlayerControl(HadesScopesLight)'),
                    (tr('Przebieg luminancji','Luma waveform'),'PlayerControl(HadesScopesLuma)'),
                    ('RGB','PlayerControl(HadesScopesRGB)'),
                    (tr('RGB – osobno','RGB parade'),'PlayerControl(HadesScopesParade)'),
                    (tr('Przestrzeń barw','Colour space'),'PlayerControl(HadesScopesColours)'),
                    (tr('Analiza całego filmu','Whole-film analysis'),'PlayerControl(HadesScopesFilm)'),
                    (tr('Wszystkie wykresy','All scopes'),'PlayerControl(HadesScopesAll)')]
                if film:items.append((tr('Analiza dźwięku','Sound analysis'),'PlayerControl(HadesScopesSound)'))
                items.append((tr('Zamknij analizator','Close analyzer'),'PlayerControl(HadesScopesClose)'))
            sub(tr('Hades – analizator','Hades – analyzer'),items)
        elif action=='film':
            sub(tr('Hades – film','Hades – film'),[(tr('Wszystkie ustawienia','All settings'),'PlayerControl(hadesfilm)'),
                (tr('Wyjście obrazu','Output'),'PlayerControl(hadesfilm,output)'),
                (tr('Profil','Profile'),'PlayerControl(hadesfilm,profile)'),
                (tr('Ostrość','Sharpness'),'PlayerControl(hadesfilm,sharpness)'),
                (tr('Dźwięk','Sound'),'PlayerControl(hadesfilm,sound)'),
                (tr('Napisy','Subtitles'),'PlayerControl(hadesfilm,subtitles)')])
        else:invoke(action)
    except Exception as exc:
        xbmc.log('Hades Native OSD: '+str(exc),xbmc.LOGERROR)
        # Never route a playback command to the skin installer.
        xbmcgui.Dialog().notification('Hades',tr('Nie udało się otworzyć menu','Could not open menu'))
    finally:
        home.clearProperty(guard)
        if osd and not selected and available():
            xbmc.executebuiltin('ActivateWindow(videoosd)',True)
            if focus and xbmc.getCondVisibility('Control.IsVisible(%d)'%focus):
                xbmc.executebuiltin('SetFocus(%d)'%focus)
