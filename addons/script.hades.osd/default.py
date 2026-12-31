"""One independent modal panel, opened explicitly (or via opt-in auto-panel)."""
import sys
import time
import xbmc
import xbmcgui
from common import ADDON_ID, BUSY, addon, busy_active, enabled_actions, notify, osd_foreground, status, supported, tr

class Panel(xbmcgui.WindowXMLDialog):
    chosen = None
    ids = ()
    def onInit(self):
        self.available = {a[0]: a for a in enabled_actions()}
        self.getControl(10).setLabel(status())
        self.getControl(11).setLabel(tr(32024))
        self.getControl(112).setLabel(tr(32021))
        for cid in range(101, 112):
            ctl = self.getControl(cid)
            if cid in self.available:
                ctl.setLabel(tr(self.available[cid][1]))
            else:
                ctl.setVisible(False)
        self.ids = tuple(sorted(self.available)) + (112,)
        # Linear navigation between visible actions; vertical jumps respect disabled controls.
        for i, cid in enumerate(self.ids):
            ctl = self.getControl(cid)
            ctl.setNavigation(self.getControl(self.ids[max(0, i-6)]),
                              self.getControl(self.ids[min(len(self.ids)-1, i+6)]),
                              self.getControl(self.ids[(i-1)%len(self.ids)]),
                              self.getControl(self.ids[(i+1)%len(self.ids)]))
        self.setFocusId(112)  # safe initial focus: Close, not a graphics switch.

    def onClick(self, controlId):
        if controlId == 112:
            self.close()
        elif controlId in self.available:
            if controlId == 111 and not xbmcgui.Dialog().yesno("Hades", tr(32023)):
                return
            self.chosen = self.available[controlId]
            self.close()

    def onAction(self, action):
        # Back/PreviousMenu close only this dialog; don't synthesize any controller event.
        if action.getId() in (9, 10, 92):
            self.close()

def run():
    if "shortcut" in sys.argv[1:]:
        from shortcut import configure
        configure()
        return
    if not supported():
        notify(tr(32022))
        return
    if "auto" in sys.argv[1:] and not osd_foreground():
        return
    home = xbmcgui.Window(10000)
    # A time-bounded guard recovers from interrupted script invocations.
    token = str(time.time())
    existing = home.getProperty(BUSY)
    if busy_active(existing):
        return
    home.setProperty(BUSY, token)
    panel = None
    chosen = None
    try:
        suffix = "bottom" if addon().getSetting("position") == "1" else "top"
        panel = Panel("HadesUniversal-" + suffix + ".xml", addon().getAddonInfo("path"), "default", "1080i")
        panel.doModal()
        chosen = panel.chosen
    finally:
        if panel:
            del panel
        if home.getProperty(BUSY) == token:
            home.clearProperty(BUSY)
    if chosen and supported() and any(a[0] == chosen[0] for a in enabled_actions()):
        # Close only VideoOSD, never another Kodi dialog or the video.
        # Native Hades functions run against fullscreen video after the menu closes.
        xbmc.executebuiltin("Dialog.Close(videoosd)", True)
        xbmc.executebuiltin(chosen[2])

if __name__ == "__main__":
    run()
