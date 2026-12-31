# Hades Universal OSD 1.0.0 (LibreELEC Hades 3.0.1 / Kodi 22)

Default: automatic non-modal Kodi notification once after VideoOSD becomes the foreground window, showing settled Hades playback data. Opening full controls is explicit: run the program add-on, or use Settings > Configure optional Y/F9 shortcut. The shortcut is opt-in, checks existing user VideoOSD mappings, changes **only** Y and F9 in that window, and is reversible. No startup map writes, physical input access, event interception, or global keymaps.

Optional full panel mode opens a separate modal window automatically once per OSD opening; it owns focus until closed. The Close button is initially selected, and Back closes only the overlay. This mode is not the default because Kodi cannot guarantee simultaneous focus in two modal dialogs. The notification stays up for the configured seconds even if OSD closes earlier; no panel is auto-reopened on nested dialogs. Nothing is injected into native skin controls.

Native Hades commands only; PPI is optional and appears when installed. Display switch appears when supported. Uses two custom layout positions. Compatible in principle with arbitrary skins via WindowXMLDialog fallback, but tested statically/mocked only. Use unmodified skins with the addon to avoid duplicate controls.

The attached native Hades Pad 2.3.6 and Pad Trace 1.0.2 retain their existing code. Trace may record private log paths/metadata; enable only when diagnosing.

References: https://github.com/hadesdevls/LibreELEC-Hades/blob/main/docs/skins.md
