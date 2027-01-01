# Hades Repository – Kodi / LibreELEC Hades

Personal private repository for Hades 3.0.1 / Kodi 22.

## Native OSD (.hades.2 / .hades.3)

The previous separate strip has been removed. The Hades button is part of the existing native OSD grouplist and uses that skin's own focus navigation. It opens the native Hades player information (which contains the available Hades settings and controls). Aeon also has a native DV output button when Player.Process(videodvoutputchoice) is nonempty. Both Arctic skins have one compact H button in each OSD variant (normal/new short/new wide/side). Their audio and video label widths shrink by 24 pixels each to fit; the side list spacing is reduced. Aeon's right group spacing is reduced to accommodate two buttons. No custom overlay, service, polling or new keymaps.

| Skin | Upstream | Hades |
| --- | --- | --- |
| Arctic Zephyr ICU | 1.0.80+final | 1.0.80+final.hades.3 |
| Arctic Zephyr Martian | 4.1.13 | 4.1.13+hades.3 |
| Aeon MQ9 Piers Mod | 1.4.5 | 1.4.5+hades.2 |

The Hades source/API reference: https://github.com/hadesdevls/LibreELEC-Hades/blob/main/docs/skins.md

## Hades Native OSD Installer 1.1.0

Replaces Hades Universal OSD 1.0.0. This program add-on installs native controls into the original three verified skin versions, on explicit confirmation, with a byte-for-byte backup and restore. Kodi Python has no supported generic injection into arbitrary existing skin OSD. Unknown or modified file hashes, old Hades .1 builds and system/read-only skins are refused. Install the new skin ZIP to update .1. Already patched .2 and .3 skins do not need the installer. Restart Kodi after updating the old add-on; if its optional Y/F9 mapping was installed, the installer contains an explicit cleanup option for its exact legacy file only.

## Hades Repository 1.3.1 offline

Install the privately delivered `repository.hades-1.3.1.zip` (41 add-ons) or `repository.hades-1.3.1-full.zip` (44 add-ons, including all three modified skins) via Kodi > Add-ons > Install from ZIP. Install only one variant. Then choose Install from repository > Hades Repository (offline).

Includes Native OSD 1.1.0, Pad 2.3.6, Pad Trace 1.0.2, Hades PPI Window 1.5.0 and all 36 required direct and transitive third-party packages plus optional Skin Info Service 2.0.3 for the three skin versions. All other optional imports and Kodi's six built-in API/resource requirements are not redistributed. The complete package index, hashes and source URLs are recorded in dependencies.lock.json. Versions are selected from Kodi Piers and Latts Piers, with the three author-maintained newer compatible versions from the jurialmunkey Alpha shared repository. Three upstream archives have only their root directory normalized to the addon ID; no code was modified. Retain all upstream licenses. These are private local-use artifacts, not a public mirror.

Hades PPI Window: https://github.com/frodo19/script.hades.ppi.window/releases/tag/v.1.5.0 . The original release ZIP is included without code changes. Installation is optional and does not change the native OSD integration or pad mappings. Its own skin override settings should be enabled only intentionally.

### Dependency modernization (1 January 2027)

- TMDb Helper 6.22.7 → 6.22.9; Jurialmunkey 0.2.39 → 0.2.41 (required by new TMDb Helper); Skin Variables 2.3.21 → 2.3.25. Verified package manifests from the author's shared repository.
- Optional Skin Info Service 2.0.3 from Kodi Piers. Hades 3.0.1 JSON-RPC is 13.2000.0, above its minimum 13.5.0. No forced installation.
- ICU .3: stop legacy no-argument daemon calls, opt into library monitor only when the optional service is enabled, and use current collection property names (`SkinInfo.Set.Genres`, `.Directors`, `.Runtime`). Martian .3: opt into the library monitor on startup when installed. Keep TMDb online monitoring unchanged. No OSD or controller changes.
- Aeon MQ9 remains .2: over 2800 references to legacy SkinHelper properties; Skin Info Service is not a drop-in replacement. Keep Skin Helper Service and associated dependencies. No newer stable compatible releases located in checked repositories for remaining packages; do not install untested betas or raw PyPI replacements.

No automatic online update. All required downloadable dependencies are bundled in the ZIPs. ZIP integrity, SHA-256, add-on manifests and minimum required dependency versions have been validated; installation and controller behavior on actual Hades hardware remain untested.

## Building

Use Python 3 and Git. Supply the original archives (no upstream music is published on GitHub).

    python build.py build icu /path/to/icu-source.zip
    python build.py build martian /path/to/martian-source.zip
    python build.py build aeon /path/to/skin.aeonmq9.piers.mod-1.4.5.zip

    python fetch_dependencies.py --directory packages
    python build_local_repository.py repository.hades-1.3.1.zip packages/*.zip --lock dependencies.lock.json
    python build_local_repository.py repository.hades-1.3.1-full.zip packages/*.zip dist/*.zip --lock dependencies.lock.json

Patches contain only the XML/metadata changes and original generated small icons. The Arctic .3 compatibility patches apply after the previous OSD patches; build_native.py remains the OSD-only generator for .2. Keep upstream licenses/credits. To regenerate adapters with build_native.py place pristine unpacked skin directories in skins/icu, skins/martian, skins/aeon. Requires Pillow. It creates local integration fixtures; run python -m unittest discover -s tests -v. Tests check exact patch application, restore, refusal of modified files and presence of native buttons. Real Hades/pad rendering and repository install must still be verified.

## Sources and licenses

- ICU: https://git.glaser.icu/ICU83/skin.arctic.zephyr.icu — CC BY-NC-SA 3.0, upstream commit edff7185b46c21748bc414ee335b5d5dcb246e08.
- Martian: https://github.com/martian89/skin.arctic.zephyr.martian/tree/v4.1.13 — CC BY-NC-SA 3.0, colours Arctic Fuse 2 CC BY-NC-SA 4.0, upstream c7cf0cb7a0b5b58d6be790fc452f03609205014c.
- Aeon MQ9: user-provided 1.4.5 archive, MarcosQui; original assets and licenses preserved in private ZIP.
