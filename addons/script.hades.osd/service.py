"""Edge-triggered, focus-safe OSD monitor. Does not hook input or alter native windows."""
import xbmc
import xbmcgui
from common import ADDON_ID, BUSY, addon, busy_active, log, notify, osd_foreground, osd_visible, status, supported, tr

class Gate:
    def __init__(self):
        self.shown = False

    def step(self, visible, foreground, available, mode, busy):
        if not visible:
            self.shown = False
        if not (visible and foreground and available and not self.shown and not busy and mode in ("1", "2")):
            return None
        self.shown = True
        return "notice" if mode == "1" else "panel"

def run():
    monitor = xbmc.Monitor()
    home = xbmcgui.Window(10000)
    gate = Gate()
    # Do not clear another script's ownership property on service startup.
    while not monitor.abortRequested():
        try:
            settings = addon()
            mode = settings.getSetting("automatic") or "1"
            active = gate.step(osd_visible(), osd_foreground(), supported(), mode, busy_active(home.getProperty(BUSY)))
            if active == "notice":
                try:
                    seconds = int(settings.getSetting("hint_seconds") or "4")
                except ValueError:
                    seconds = 4
                notify(status() + " | " + tr(32026), seconds)
            elif active == "panel":
                # Optional mode: this is a real modal window and takes exclusive focus.
                xbmc.executebuiltin("RunScript(" + ADDON_ID + ",auto)")
        except Exception as exc:
            log(exc)
        if monitor.waitForAbort(0.35):
            break

if __name__ == "__main__":
    run()
