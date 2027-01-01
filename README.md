# Hades Repository – Kodi / LibreELEC Hades

Personal private repository for Hades 3.0.1 / Kodi 22.

## Native OSD (.hades.2)

The previous separate strip has been removed. The Hades button is part of the existing native OSD grouplist and uses that skin's own focus navigation. It opens the native Hades player information (which contains the available Hades settings and controls). Aeon also has a native DV output button when Player.Process(videodvoutputchoice) is nonempty. Both Arctic skins have one compact H button in each OSD variant (normal/new short/new wide/side). Their audio and video label widths shrink by 24 pixels each to fit; the side list spacing is reduced. Aeon's right group spacing is reduced to accommodate two buttons. No custom overlay, service, polling or new keymaps.

| Skin | Upstream | Hades |
| --- | --- | --- |
| Arctic Zephyr ICU | 1.0.80+final | 1.0.80+final.hades.2 |
| Arctic Zephyr Martian | 4.1.13 | 4.1.13+hades.2 |
| Aeon MQ9 Piers Mod | 1.4.5 | 1.4.5+hades.2 |

The Hades source/API reference: https://github.com/hadesdevls/LibreELEC-Hades/blob/main/docs/skins.md

## Hades Native OSD Installer 1.1.0

Replaces Hades Universal OSD 1.0.0. This program add-on installs native controls into the original three verified skin versions, on explicit confirmation, with a byte-for-byte backup and restore. Kodi Python has no supported generic injection into arbitrary existing skin OSD. Unknown or modified file hashes, old Hades .1 builds and system/read-only skins are refused. Install the new skin ZIP to update .1. Already patched .2 skins do not need the installer. Restart Kodi after updating the old add-on; if its optional Y/F9 mapping was installed, the installer contains an explicit cleanup option for its exact legacy file only.

## Hades Repository 1.2.0 offline

Install repository/repository.hades-1.2.0.zip via Kodi > Add-ons > Install from ZIP, followed by Install from repository > Hades Repository (offline). Contains Native OSD 1.1.0, Hades Pad 2.3.6 and Hades Pad Trace 1.0.2. Full variant contains three modified skins as well and is delivered privately. Install only one repository variant. No automatic online updates; dependencies of skins may need other Kodi repositories.

## Building

Use Python 3 and Git. Supply the original archives (no upstream music is published on GitHub).

    python build.py build icu /path/to/icu-source.zip
    python build.py build martian /path/to/martian-source.zip
    python build.py build aeon /path/to/skin.aeonmq9.piers.mod-1.4.5.zip

    python build_local_repository.py repository.hades-1.2.0-full.zip packages/*.zip dist/*.zip

Patches contain only the XML/metadata changes and original generated small icons. Keep upstream licenses/credits. To regenerate adapters with build_native.py place pristine unpacked skin directories in skins/icu, skins/martian, skins/aeon. Requires Pillow. It creates local integration fixtures; run python -m unittest discover -s tests -v. Tests check exact patch application, restore, refusal of modified files and presence of native buttons. Real Hades/pad rendering and repository install must still be verified.

## Sources and licenses

- ICU: https://git.glaser.icu/ICU83/skin.arctic.zephyr.icu — CC BY-NC-SA 3.0, upstream commit edff7185b46c21748bc414ee335b5d5dcb246e08.
- Martian: https://github.com/martian89/skin.arctic.zephyr.martian/tree/v4.1.13 — CC BY-NC-SA 3.0, colours Arctic Fuse 2 CC BY-NC-SA 4.0, upstream c7cf0cb7a0b5b58d6be790fc452f03609205014c.
- Aeon MQ9: user-provided 1.4.5 archive, MarcosQui; original assets and licenses preserved in private ZIP.
