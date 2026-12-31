"""Hades native commands; no global input hooks, device access or keymap writes."""
import time
import xbmc
import xbmcgui
import xbmcaddon

ADDON_ID = "script.hades.osd"
BUSY = "hades.universal.osd.busy"
OSD_ID = 12901
SIGNALS = {"dv": "Dolby Vision", "pq": "HDR10", "hdr10plus": "HDR10+", "hlg": "HLG", "hdrgamma": "HDR gamma", "sdr": "SDR"}
# Id, localized label, documented Kodi/Hades builtin
ACTIONS = (
    (101, 32010, "PlayerControl(HadesDVOutput)"),
    (102, 32011, "PlayerControl(HadesUpscaler)"),
    (103, 32012, "ActivateWindow(osdvideosettings)"),
    (104, 32013, "PlayerControl(HadesScopes)"),
    (105, 32014, "ActivateWindow(hadesplayerinfo)"),
    (106, 32015, "PlayerControl(HadesMiniLine)"),
    (107, 32016, "RunScript(script.hades.ppi.window)"),
    (108, 32017, "ActivateWindow(osdaudiosettings)"),
    (109, 32018, "Action(switchdisplay)"),
    (110, 32019, "Action(resendsignal)"),
    (111, 32020, "PlayerControl(HadesRestorePicture)"),
)

def addon():
    return xbmcaddon.Addon(ADDON_ID)

def tr(n):
    return addon().getLocalizedString(n)

def condition(query):
    return bool(xbmc.getCondVisibility(query))

def prop(name):
    return xbmc.getInfoLabel("Window(Home).Property(" + name + ")")

def supported():
    return condition("Player.HasVideo") and not condition("VideoPlayer.HasMenu") and (
        prop("hades.info.api") == "1" or prop("hades.play.state") in ("starting", "ready", "changing")
    )

def osd_visible():
    return condition("Window.IsVisible(videoosd)")

def osd_foreground():
    return xbmcgui.getCurrentWindowDialogId() == OSD_ID and osd_visible()

def status():
    # The summary is only current in the ready state.
    if prop("hades.play.state") != "ready":
        return tr(32025)
    first = prop("hades.play.id")
    values = [prop("hades.sum.vbadge"), prop("hades.sum.abadge"), SIGNALS.get(prop("hades.out.signal"), ""), prop("hades.out.mode")]
    if not first or first != prop("hades.play.id") or prop("hades.play.state") != "ready":
        return tr(32025)
    return "  •  ".join(v for v in values if v) or tr(32025)

def enabled_actions():
    settings = addon()
    return tuple(a for a in ACTIONS if not (
        a[0] == 107 and (settings.getSetting("show_ppi") == "false" or not condition("System.AddonIsEnabled(script.hades.ppi.window)"))
        or a[0] == 109 and (settings.getSetting("show_display") == "false" or not condition("System.CanSwitchDisplay"))
    ))

def busy_active(value):
    try:
        return bool(value) and 0 <= time.time() - float(value) < 600
    except (ValueError, TypeError):
        return False

def notify(message, seconds=4):
    xbmcgui.Dialog().notification("Hades Universal OSD", message, xbmcgui.NOTIFICATION_INFO, max(2, min(15, seconds))*1000, False)

def log(message):
    xbmc.log("Hades Universal OSD: " + str(message), xbmc.LOGINFO)
