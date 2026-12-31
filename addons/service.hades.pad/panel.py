"""User-invoked settings; no automatic controller configuration popup."""
import xbmc
import xbmcgui
from native import (VERSION, LABEL, MODES, apply, mode, options, status, log,
                    reset, reset_candidates, reset_backups, restore_reset, DEFAULTS)

D = xbmcgui.Dialog()
TITLE = 'Hades Pad ' + VERSION

def show_result(result):
    msg = 'Wybrany tryb: ' + LABEL[result['mode']] + '.'
    r = result['reload']
    if r == 'confirmed':
        msg += '\nKodi ponownie wczytało mapowania.'
    elif r == 'requested':
        msg += '\nWysłano polecenie przeładowania. Sprawdź odtwarzanie filmu; jeśli efektu brak, uruchom ponownie Kodi.'
    elif r == 'restart':
        msg += '\nUruchom ponownie Kodi, aby zastosować zmiany.'
    else:
        msg += '\nKonfiguracja już jest zapisana.'
    D.ok(TITLE, msg)

def edit_playback():
    while True:
        opts = options()
        n = D.select('Hades – funkcje filmu', [
            'A: ' + ('warstwa OSD' if opts['a_osd'] else 'pauza / wznowienie'),
            'X: warstwa OSD (zawsze)',
            'Prawy analog: ' + ('głośność' if opts['right_volume'] else 'natywne Kodi'),
            'Analogowe przewijanie: ' + ('profil Hades' if opts['analog_seek'] else 'natywne Kodi'),
            'Przywróć ustawienia Hades'])
        if n < 0:
            return
        if n == 1:
            D.ok(TITLE, 'X otwiera dolną belkę filmu. Poza pełnoekranowym odtwarzaniem działa natywnie.')
            continue
        if n == 4:
            if not D.yesno(TITLE, 'Przywrócić domyślne opcje filmu?'):
                continue
            opts = dict(DEFAULTS)
        else:
            name = {0: 'a_osd', 2: 'right_volume', 3: 'analog_seek'}[n]
            opts[name] = not opts[name]
        result = apply(mode(), opts)
        if result['mode'] == 'hades':
            show_result(result)
        else:
            D.ok(TITLE, 'Zapisano opcje filmu. Zaczną działać po włączeniu trybu Hades.')

def advanced():
    while True:
        n = D.select('Hades Pad – kopie i reset', [
            'Usuń tylko nakładki Hades',
            'Reset mapowania urządzeń 8BitDo',
            'Reset wszystkich map fizycznych Kodi',
            'Pełny reset mapowań użytkownika Kodi',
            'Przywróć kopię resetu'])
        if n < 0:
            return
        if n == 4:
            copies = reset_backups()
            if not copies:
                D.ok(TITLE, 'Brak kopii resetu.')
                continue
            i = D.select('Wybierz kopię (najnowsza pierwsza)', [p.name for p in copies])
            if i >= 0 and D.yesno(TITLE, 'Przywrócić pliki z kopii? Obecne mapowania zostaną wcześniej skopiowane.'):
                count = restore_reset(copies[i])
                D.ok(TITLE, str(count) + ' map przywrócono. Uruchom ponownie Kodi.')
            continue
        level = ('hades', '8bitdo', 'controllers', 'full')[n]
        paths = reset_candidates(level)
        D.textviewer('Pliki do resetu', '\n'.join(str(p) for p in paths) or 'Brak plików')
        warning = ('\nPo restarcie może być wymagane ponowne mapowanie kontrolera. '
                   'Przygotuj klawiaturę.' if n else '')
        if D.yesno(TITLE, 'Utworzyć kopię i usunąć ' + str(len(paths)) +
                   ' plików? Tryb Hades zostanie wyłączony.' + warning):
            count, dest = reset(level)
            D.ok(TITLE, str(count) + ' plików. Kopia: ' + str(dest) + '\nUruchom ponownie Kodi.')

def run():
    while True:
        selected = mode()
        labels = [('✓ ' if selected == m else '    ') + label for m, label in zip(
            MODES, ('Hades Pad – funkcje filmu', 'Kodi natywny – oryginalne funkcje', 'OFF – bez nakładki Hades'))]
        n = D.select(TITLE + ' | ' + LABEL[selected], labels + [
            'Ustawienia funkcji Hades',
            'Konfiguruj kontroler w oryginalnym oknie Kodi',
            'Przeładuj zapisany tryb',
            'Diagnostyka',
            'Kopie i reset mapowań'])
        if n < 0:
            return
        if n < 3:
            try:
                show_result(apply(MODES[n], force_reload=True))
            except Exception as exc:
                log('błąd aktywacji: ' + repr(exc), True)
                D.ok(TITLE, 'Nie udało się zmienić trybu: ' + str(exc))
        elif n == 3:
            edit_playback()
        elif n == 4:
            # Close our own panel before delegating to the genuine controller dialog.
            xbmc.executebuiltin('ActivateWindow(gamecontrollers)')
            return
        elif n == 5:
            show_result(apply(selected, force_reload=True))
        elif n == 6:
            D.textviewer('Diagnostyka Hades Pad', status())
        else:
            advanced()

if __name__ == '__main__':
    try:
        run()
    except Exception as exc:
        log('błąd panelu: ' + repr(exc), True)
        D.ok(TITLE, str(exc))
