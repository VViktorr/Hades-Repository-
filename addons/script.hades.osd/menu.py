"""One modal selection in the active skin; no input listener or background service."""
import xbmc
import xbmcgui
import xbmcvfs

SUPPORT='Player.HasVideo + !VideoPlayer.HasMenu + [String.IsEqual(Window(Home).Property(hades.info.api),1) | !String.IsEmpty(Window(Home).Property(hades.play.state))]'
def available():
    return xbmc.getCondVisibility(SUPPORT)

def run():
    if not available(): return
    pl=xbmc.getLanguage(xbmc.ISO_639_1).lower().startswith('pl')
    def tr(p,e):return p if pl else e
    def choose(title,options):
        return xbmcgui.Dialog().select(title,[label for label,action in options])
    home=xbmcgui.Window(10000)
    guard='hades.osd.menu.open'
    if home.getProperty(guard):return
    home.setProperty(guard,'1')
    osd=xbmc.getCondVisibility('Window.IsVisible(videoosd)')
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
        film=xbmcvfs.exists('special://xbmc/system/hades/overlays/DialogHadesFilm.xml')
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
            sub(tr('Hades – analizator','Hades – analyzer'),[
                (tr('Otwórz analizator','Open analyzer'),'PlayerControl(HadesScopesOpen)'),
                (tr('Rozkład światła','Light distribution'),'PlayerControl(HadesScopesLight)'),
                (tr('Przebieg luminancji','Luma waveform'),'PlayerControl(HadesScopesLuma)'),
                ('RGB','PlayerControl(HadesScopesRGB)'),
                (tr('RGB – osobno','RGB parade'),'PlayerControl(HadesScopesParade)'),
                (tr('Przestrzeń barw','Colour space'),'PlayerControl(HadesScopesColours)'),
                (tr('Analiza całego filmu','Whole-film analysis'),'PlayerControl(HadesScopesFilm)'),
                (tr('Wszystkie wykresy','All scopes'),'PlayerControl(HadesScopesAll)'),
                (tr('Zamknij analizator','Close analyzer'),'PlayerControl(HadesScopesClose)')])
        elif action=='film':
            sub(tr('Hades – film','Hades – film'),[(tr('Wszystkie ustawienia','All settings'),'PlayerControl(hadesfilm)'),
                (tr('Wyjście obrazu','Output'),'PlayerControl(hadesfilm,output)'),
                (tr('Profil','Profile'),'PlayerControl(hadesfilm,profile)'),
                (tr('Ostrość','Sharpness'),'PlayerControl(hadesfilm,sharpness)'),
                (tr('Dźwięk','Sound'),'PlayerControl(hadesfilm,sound)'),
                (tr('Napisy','Subtitles'),'PlayerControl(hadesfilm,subtitles)')])
        else:invoke(action)
    finally:
        home.clearProperty(guard)
        if osd and not selected and available():xbmc.executebuiltin('ActivateWindow(videoosd)')
