"""Generate self-contained, private, offline Kodi repository ZIP from local addon ZIPs."""
from pathlib import Path, PurePosixPath
import argparse, hashlib, re, zipfile, xml.etree.ElementTree as ET

ID = "repository.hades"
VERSION = "1.3.0"
BASE = "special://home/addons/repository.hades/packages/"
def build(paths, target, lock=None):
    index = ET.Element("addons")
    manifest = ET.Element("addon", {"id": ID, "name": "Hades Repository (offline)", "version": VERSION, "provider-name": "Hades Local"})
    extension = ET.SubElement(manifest, "extension", {"point": "xbmc.addon.repository", "name": "Hades Repository"})
    d = ET.SubElement(extension, "dir")
    ET.SubElement(d, "info", {"compressed": "false"}).text = BASE + "addons.xml"
    ET.SubElement(d, "checksum", {"verify": "sha256"}).text = BASE + "addons.xml.sha256"
    ET.SubElement(d, "datadir", {"zip": "true"}).text = BASE
    ET.SubElement(d, "hashes").text = "sha256"
    meta = ET.SubElement(manifest, "extension", {"point": "xbmc.addon.metadata"})
    ET.SubElement(meta, "summary", {"lang": "pl_PL"}).text = "Prywatne, lokalne repozytorium dodatków Hades"
    ET.SubElement(meta, "summary", {"lang": "en_GB"}).text = "Private offline Hades addons repository"
    ET.SubElement(meta, "platform").text = "all"
    seen = set()
    with zipfile.ZipFile(target, "x", zipfile.ZIP_STORED) as out:
        for path in paths:
            with zipfile.ZipFile(path) as z:
                m = [n for n in z.namelist() if len(PurePosixPath(n).parts)==2 and n.endswith("/addon.xml")]
                if len(m) != 1 or z.testzip() is not None:
                    raise ValueError(f"Invalid add-on: {path}")
                addon = ET.fromstring(z.read(m[0]))
            ident, version = addon.get("id",""), addon.get("version","")
            if PurePosixPath(m[0]).parts[0] != ident or ident in seen or not re.fullmatch(r"[a-zA-Z0-9._-]+", ident) or not re.fullmatch(r"[a-zA-Z0-9.+~_-]+", version):
                raise ValueError(f"Wrong or duplicate addon id: {ident}")
            seen.add(ident)
            index.append(addon)
            dest = f"{ID}/packages/{ident}/{ident}-{version}.zip"
            out.write(path, dest)
            with path.open("rb") as f:
                out.writestr(dest + ".sha256", hashlib.file_digest(f, "sha256").hexdigest())
        if lock is not None:
            out.write(lock, f"{ID}/dependencies.lock.json")
        data = ET.tostring(index, encoding="utf-8", xml_declaration=True)
        out.writestr(f"{ID}/addon.xml", ET.tostring(manifest, encoding="utf-8", xml_declaration=True))
        out.writestr(f"{ID}/packages/addons.xml", data)
        out.writestr(f"{ID}/packages/addons.xml.sha256", hashlib.sha256(data).hexdigest())
    with zipfile.ZipFile(target) as z:
        if z.testzip() is not None: raise ValueError("Invalid generated repository ZIP")
    return seen

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("target", type=Path)
    p.add_argument("packages", nargs="+", type=Path)
    p.add_argument("--lock", type=Path)
    a=p.parse_args()
    print("Repository:", ", ".join(sorted(build(a.packages, a.target, a.lock))))
