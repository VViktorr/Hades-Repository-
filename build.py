#!/usr/bin/env python3
"""Build a Hades skin from a user-supplied upstream archive; optionally index ZIPs for Kodi."""
import argparse
import hashlib
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import tempfile
from urllib.parse import urlparse
import xml.etree.ElementTree as ET
import zipfile

HERE = Path(__file__).resolve().parent
SKINS = {
    "icu": ("skin.arctic.zephyr.icu", "1.0.80+final", "1.0.80+final.hades.5", "arctic-icu.patch"),
    "martian": ("skin.arctic.zephyr.martian", "4.1.13", "4.1.13+hades.5", "arctic-martian.patch"),
    "aeon": ("skin.aeonmq9.piers.mod", "1.4.5", "1.4.5+hades.5", "aeon-mq9.patch"),
}

def package(variant, archive, out):
    aid, original, version, patch = SKINS[variant]
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    target = out / f"{aid}-{version}.zip"
    if target.exists():
        raise FileExistsError(target)
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        with zipfile.ZipFile(archive) as z:
            seen = set()
            for item in z.infolist():
                p = PurePosixPath(item.filename)
                if (p.is_absolute() or ".." in p.parts or "\\" in item.filename
                    or any(":" in x for x in p.parts)
                    or stat.S_ISLNK(item.external_attr >> 16)
                    or item.filename in seen):
                    raise ValueError(f"Unsafe or duplicate ZIP entry: {item.filename}")
                seen.add(item.filename)
            z.extractall(folder)
        roots = [p for p in folder.iterdir() if (p / "addon.xml").is_file()]
        if len(roots) != 1:
            raise ValueError("Archive must contain exactly one skin folder.")
        root = roots[0]
        addon = ET.parse(root / "addon.xml").getroot()
        if (addon.get("id"), addon.get("version")) != (aid, original):
            raise ValueError(f"Expected {aid} {original}")
        patchfile = HERE / "patches" / patch
        subprocess.run(["git", "apply", "--check", str(patchfile)], cwd=root, check=True)
        subprocess.run(["git", "apply", str(patchfile)], cwd=root, check=True)
        if variant in ("icu", "martian"):
            compat = HERE / "patches" / f"arctic-{variant}-skininfo.patch"
            subprocess.run(["git", "apply", "--check", str(compat)], cwd=root, check=True)
            subprocess.run(["git", "apply", str(compat)], cwd=root, check=True)
        menu = HERE / "patches" / f"{variant}-menu.patch"
        subprocess.run(["git", "apply", "--check", str(menu)], cwd=root, check=True)
        subprocess.run(["git", "apply", str(menu)], cwd=root, check=True)
        fix = HERE / "patches" / f"{variant}-menu-fix.patch"
        subprocess.run(["git", "apply", "--check", str(fix)], cwd=root, check=True)
        subprocess.run(["git", "apply", str(fix)], cwd=root, check=True)
        if variant == "aeon":
            modern = HERE / "patches" / "aeon-dependencies.patch"
            subprocess.run(["git", "apply", "--check", str(modern)], cwd=root, check=True)
            subprocess.run(["git", "apply", str(modern)], cwd=root, check=True)
        addon = ET.parse(root / "addon.xml").getroot()
        if (addon.get("id"), addon.get("version")) != (aid, version):
            raise ValueError("Unexpected addon metadata after patch")
        for path in root.glob("*/Includes_HadesOSD.xml"):
            ET.parse(path)
        # Keep the original assets and licenses intact; no remote code execution.
        with zipfile.ZipFile(target, "x", zipfile.ZIP_DEFLATED, compresslevel=5) as z:
            for path in sorted(root.rglob("*")):
                if path.is_file():
                    z.write(path, PurePosixPath(aid) / path.relative_to(root).as_posix())
    with zipfile.ZipFile(target) as z:
        if z.testzip() is not None:
            raise ValueError("Damaged output ZIP")
    return target

def repository(packages, out, base_url):
    url = urlparse(base_url)
    if url.scheme not in ("http", "https") or not url.netloc or url.query or url.fragment or url.username or url.password:
        raise ValueError("Use an actual HTTP(S) base URL accessible from Kodi, without credentials.")
    base_url = base_url.rstrip("/") + "/"
    if out.exists() and any(out.iterdir()):
        raise FileExistsError("Repository output must be empty")
    out.mkdir(parents=True, exist_ok=True)
    addons = ET.Element("addons")
    seen = set()
    for path in packages:
        with zipfile.ZipFile(path) as z:
            manifests = [n for n in z.namelist() if len(PurePosixPath(n).parts) == 2 and n.endswith("/addon.xml")]
            if len(manifests) != 1:
                raise ValueError(f"Invalid add-on ZIP: {path}")
            addon = ET.fromstring(z.read(manifests[0]))
            aid, version = addon.get("id", ""), addon.get("version", "")
            if not re.fullmatch(r"[a-zA-Z0-9._-]+", aid) or not re.fullmatch(r"[a-zA-Z0-9.+~_-]+", version) or aid in seen:
                raise ValueError("Invalid or duplicate addon id/version")
            if PurePosixPath(manifests[0]).parts[0] != aid:
                raise ValueError(f"Wrong ZIP folder: {path}")
            if not any((aid, version) == (s[0], s[2]) for s in SKINS.values()):
                raise ValueError(f"Unknown patched skin: {aid} {version}")
            seen.add(aid)
            addons.append(addon)
        dest = out / aid
        dest.mkdir()
        # Kodi repository archive filename must exactly match addon.xml version.
        shutil.copyfile(path, dest / f"{aid}-{version}.zip")
        # MD5 sidecar is generated for Kodi repository compatibility.
    aid, version = "repository.hades", "1.0.0"
    repo = ET.Element("addon", {"id": aid, "name": "Hades Repository", "version": version, "provider-name": "Hades community adaptation"})
    ext = ET.SubElement(repo, "extension", {"point": "xbmc.addon.repository", "name": "Hades Repository"})
    directory = ET.SubElement(ext, "dir")
    ET.SubElement(directory, "info", {"compressed": "false"}).text = base_url + "addons.xml"
    ET.SubElement(directory, "checksum").text = base_url + "addons.xml.md5"
    ET.SubElement(directory, "datadir", {"zip": "true"}).text = base_url
    meta = ET.SubElement(repo, "extension", {"point": "xbmc.addon.metadata"})
    ET.SubElement(meta, "summary", {"lang": "en_GB"}).text = "Personal Hades skin repository"
    ET.SubElement(meta, "platform").text = "all"
    repo_xml = ET.tostring(repo, encoding="utf-8", xml_declaration=True)
    folder = out / aid
    folder.mkdir()
    target = folder / f"{aid}-{version}.zip"
    with zipfile.ZipFile(target, "x", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"{aid}/addon.xml", repo_xml)
    addons.append(repo)
    xml = ET.tostring(addons, encoding="utf-8", xml_declaration=True)
    (out / "addons.xml").write_bytes(xml)
    (out / "addons.xml.md5").write_text(hashlib.md5(xml).hexdigest(), encoding="ascii")
    return target

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    p = subs.add_parser("build")
    p.add_argument("variant", choices=SKINS)
    p.add_argument("archive", type=Path)
    p.add_argument("--out", type=Path, default=Path("dist"))
    p = subs.add_parser("repository")
    p.add_argument("packages", nargs="+", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--base-url", required=True)
    args = parser.parse_args()
    print(package(args.variant, args.archive, args.out) if args.command == "build" else repository(args.packages, args.out, args.base_url))

if __name__ == "__main__":
    main()
