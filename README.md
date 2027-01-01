# Hades Repository – Kodi / LibreELEC Hades

Public HTTPS distribution repository for Hades 3.0.1 / Kodi 22.

## Native OSD menu (January 1, 2027)

One native Hades control is at the right end of the video OSD. Arctic standard and wide layouts use a 132px fixed label without an inherited width; short and side layouts and Aeon use a native monochrome icon. Native group focus navigation and cancellation return to the original OSD control. It opens a standard selection dialog, with Hades player information, statistics, picture settings, scopes, mini line, QR sharing, optional PPI Window, and detected 3.1 film/episode features. No extra keymaps or background service.

| Skin | Upstream | Hades |
| --- | --- | --- |
| Arctic Zephyr ICU | 1.0.80+final | 1.0.80+final.hades.5 |
| Arctic Zephyr Martian | 4.1.13 | 4.1.13+hades.5 |
| Aeon MQ9 Piers Mod | 1.4.5 | 1.4.5+hades.5 |

Hades Native OSD 1.2.1 updates the exact existing .2/.3 and original skin OSD files while video is stopped, with backup and restore, without downloading the full skin again. Start from Programs and select Install or update menu; reload the skin. Matching XML is supported even when the skin version differs. Unknown XML is refused only for installation. While video plays, RunScript(script.hades.osd,menu) or a direct add-on launch opens the universal feature menu without any adapter. New full private skin ZIPs require 1.2.1. The original PPI Window remains unchanged.

## Native OSD 1.2.2 – Piers adaptive layouts

New adaptive engine finds native video OSD settings groups and static settings lists; known skin-specific adapters cover Amber standard/compact/ultra, Arctic Zephyr Mod, Xperience1080, Copacetic and writable Estuary. It retains all previous exact ICU/Martian/MQ9 adapters, avoids duplicate Hades buttons, and restores focus on cancellation. Select active skin or another installed skin from Programs. The scan lists compatible installed skins before changing files. All modifications need confirmation and a backup; system read-only skins and unrecognized structures are untouched. No keymaps or separate panel. All skins can invoke the menu during playback through RunScript(script.hades.osd,menu). Tests use 17 upstream layout snapshots (not every exact current Piers version) and previous exact adapters; actual device rendering remains untested. The existing private Aeon full setup embeds Native OSD 1.2.1; update that addon to 1.2.2 after installation.

## Hades Repository 1.3.8 online (HTTPS)

Install [the small repository ZIP](https://raw.githubusercontent.com/VViktorr/Hades-Repository-/main/online/repository.hades/repository.hades-1.3.8.zip) once in Kodi via Add-ons > Install from ZIP, then Install from repository > Hades Repository. Existing repository.hades installations can be upgraded with this ZIP. No local HTTP server, GitHub token or public Pages configuration is required.

The repository index, addon archives and SHA-256 sidecars are served directly from the public GitHub raw endpoint.
The index contains 44 add-ons (all previous dependencies and Hades utilities) plus the repository itself, for a total of 45.
The three full modified skin ZIPs remain available privately; install them separately. Their dependencies are available online. Install Hades – Aeon MQ9 Dependencies 1.1.0 from the repository to resolve all required Aeon add-ons, including Artwork Helper 0.9.2, Skin Helper Service and Native OSD, in one Kodi transaction. The platform-specific Pillow (script.module.pil) is supplied by Kodi/Hades and is not redistributed.
Aeon MQ9 Hades source patch and build instructions: https://github.com/VViktorr/AeonMq9-Hades.
The Arctic adaptations remain in the project patches. No original soundtrack audio is published publicly.
Hades PPI Window remains the unmodified author's v1.5.0 release.

### Dependency modernization (1 January 2027)

- TMDb Helper 6.22.7 → 6.22.9; Jurialmunkey 0.2.39 → 0.2.41 (required by new TMDb Helper); Skin Variables 2.3.21 → 2.3.25. Verified package manifests from the author's shared repository.
- Optional Skin Info Service 2.0.3 from Kodi Piers. Hades 3.0.1 JSON-RPC is 13.2000.0, above its minimum 13.5.0. No forced installation.
- ICU .3: stop legacy no-argument daemon calls, opt into library monitor only when the optional service is enabled, and use current collection property names (`SkinInfo.Set.Genres`, `.Directors`, `.Runtime`). Martian .3: opt into the library monitor on startup when installed. Keep TMDb online monitoring unchanged. No OSD or controller changes.
- Aeon MQ9 .5: Metadata Editor 3.0.3 replaces Library Editor in the context menu and both video info layouts, using explicit DBID and DBType. Disc Art Maker minimum 1.5.3, Skin Helper Service 1.30.2 and metadatautils 1.30.7 (TV show ratings fixes). The optional in-place installer requires the verified Native OSD 1.2.1 files; explicitly confirms changes, saves rollback, and requires Kodi restart. The legacy Library Editor remains in the repository for older skins. Skin Info Service is not a drop-in replacement for the 2800+ legacy properties; Artwork Helper is still needed for multiimage routes. No forced migration of these helpers.

Kodi can check the public repository for new versions. The current downloadable dependencies are indexed with SHA-256. Installation and controller behavior on actual Hades hardware remain untested.

## Aeon MQ9 automatic offline setup 1.0.0

New Program add-on: **Hades – Aeon MQ9 Dependency Setup** (script.hades.aeon.setup). It requires only Kodi Python to install, and contains 29 validated dependency ZIPs: no GitHub connection is needed while executing it. Switch away from Aeon, stop playback, launch the program, confirm, restart Kodi. It stages missing/outdated user addons, retains newer versions and userdata, preserves previous files in a backup, then enables installed add-ons via Kodi JSON-RPC after restart. System Pillow and Kodi APIs must already be present and compatible; no fake system modules or direct database changes. If an old dependency installer cannot resolve Disc Art Maker, use this setup instead. The old 1.1.0 migration program remains available for older Aeon versions.

The private **Full Setup** includes Aeon MQ9 Hades .6 and all 29 dependencies. It has a distinct add-on ID so the smaller online update cannot replace its payload. The complete skin archive is not published because it contains upstream third-party assets. Rebuild the private package with your authorized .5 skin ZIP:

    python aeon-setup/build_setup.py --online online --out dist --skin /path/to/skin.aeonmq9.piers.mod-1.4.5+hades.5.zip

Tests validate dependency graphs, version comparisons, archive hashes, unsafe paths and rollback. Real Kodi UI/startup behavior still requires a Hades hardware test.

## Building

Use Python 3 and Git. Supply the original archives (no upstream music is published on GitHub).

    python build.py build icu /path/to/icu-source.zip
    python build.py build martian /path/to/martian-source.zip
    python build.py build aeon /path/to/skin.aeonmq9.piers.mod-1.4.5.zip

    python fetch_dependencies.py --directory packages
    python build_online_repository.py --out online-new packages/*.zip

Publish the generated online-new contents to online/ atomically; bump the version in the builder when changing the repository installer manifest. Review redistribution rights before adding new public packages.

Patches contain only the XML/metadata changes and original generated small icons. The Arctic .3 compatibility patches apply after the previous OSD patches, then the new menu patches apply; build_native.py remains the OSD-only generator for .2. Keep upstream licenses/credits. To regenerate adapters with build_native.py place pristine unpacked skin directories in skins/icu, skins/martian, skins/aeon. Requires Pillow. It creates local integration fixtures; run python -m unittest discover -s tests -v. Tests check exact patch application, restore, refusal of modified files and presence of native buttons. Real Hades/pad rendering and repository install must still be verified.

## Sources and licenses

- ICU: https://git.glaser.icu/ICU83/skin.arctic.zephyr.icu — CC BY-NC-SA 3.0, upstream commit edff7185b46c21748bc414ee335b5d5dcb246e08.
- Martian: https://github.com/martian89/skin.arctic.zephyr.martian/tree/v4.1.13 — CC BY-NC-SA 3.0, colours Arctic Fuse 2 CC BY-NC-SA 4.0, upstream c7cf0cb7a0b5b58d6be790fc452f03609205014c.
- Aeon MQ9: user-provided 1.4.5 archive, MarcosQui; original assets and licenses preserved in private ZIP.
