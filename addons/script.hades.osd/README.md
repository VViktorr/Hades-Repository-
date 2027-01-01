# Hades Native OSD Installer 1.1.0

This replaces the previous overlay implementation. No service registration, polling, automatic dialogs or keymap installation. Native Kodi Python API does not expose a reliable supported hook for inserting a focusable button in arbitrary skins. This add-on edits exact, verified versions of user-installed skins only:

- Arctic Zephyr ICU 1.0.80+final
- Arctic Zephyr Martian 4.1.13
- Aeon MQ9 Piers Mod 1.4.5

Open the program add-on with playback stopped, confirm install, and reload the skin. Original bytes are backed up in add-on data. Restore refuses to overwrite a skin updated or changed outside this installer. Hades.2 ZIPs already have the buttons and do not require this tool. For previous hades.1 builds, install the new skin ZIP instead. Unknown skin/version/file hashes are refused; built-in read-only skins are never edited. To remove an optional Y/F9 shortcut installed by 1.0.0, use the explicit cleanup menu. Restart Kodi after upgrading from 1.0.0 to stop any old service still running.
