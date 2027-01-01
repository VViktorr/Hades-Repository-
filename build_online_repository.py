"""Generate a standard HTTPS Kodi repository and its one-time installer."""
from pathlib import Path, PurePosixPath
import argparse, hashlib, re, shutil, zipfile, xml.etree.ElementTree as ET

ID = "repository.hades"
VERSION = "1.3.6"
BASE = "https://raw.githubusercontent.com/VViktorr/Hades-Repository-/main/online/"

def checksum(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def build(packages, output):
    output.mkdir(parents=True, exist_ok=False)
    index = ET.Element("addons")
    manifest = ET.Element("addon", {"id": ID, "name": "Hades Repository", "version": VERSION, "provider-name": "Hades community adaptation"})
    extension = ET.SubElement(manifest, "extension", {"point": "xbmc.addon.repository", "name": "Hades Repository"})
    d = ET.SubElement(extension, "dir")
    ET.SubElement(d, "info", {"compressed": "false"}).text = BASE + "addons.xml"
    ET.SubElement(d, "checksum", {"verify": "sha256"}).text = BASE + "addons.xml.sha256"
    ET.SubElement(d, "datadir", {"zip": "true"}).text = BASE
    ET.SubElement(d, "hashes").text = "sha256"
    meta = ET.SubElement(manifest, "extension", {"point": "xbmc.addon.metadata"})
    ET.SubElement(meta, "summary", {"lang": "pl_PL"}).text = "Repozytorium dodatków Hades online"
    ET.SubElement(meta, "summary", {"lang": "en_GB"}).text = "Hades add-ons repository (HTTPS)"
    ET.SubElement(meta, "platform").text = "all"
    seen = {ID}
    def add_zip(source, addon):
        aid, version = addon.get("id"), addon.get("version")
        dest = output / aid / f"{aid}-{version}.zip"
        dest.parent.mkdir(parents=True, exist_ok=True)
        if source != dest:
            shutil.copyfile(source, dest)
        dest.with_suffix(".zip.sha256").write_text(checksum(dest)+"\n", encoding="ascii")
        index.append(addon)
        return dest
    for p in sorted(packages):
        with zipfile.ZipFile(p) as z:
            names = [n for n in z.namelist() if len(PurePosixPath(n).parts)==2 and n.endswith("/addon.xml")]
            if len(names)!=1 or z.testzip() is not None:
                raise ValueError(f"Bad addon ZIP: {p}")
            addon = ET.fromstring(z.read(names[0]))
            aid, version = addon.get("id"), addon.get("version")
            if aid in seen or PurePosixPath(names[0]).parts[0]!=aid or not re.fullmatch(r"[a-zA-Z0-9._-]+",aid) or not re.fullmatch(r"[a-zA-Z0-9.+~_-]+",version):
                raise ValueError(f"Invalid or duplicate addon: {p}")
        seen.add(aid)
        add_zip(p, addon)
    dest = output / ID / f"{ID}-{VERSION}.zip"
    dest.parent.mkdir()
    with zipfile.ZipFile(dest, "x", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"{ID}/addon.xml", ET.tostring(manifest, encoding="utf-8", xml_declaration=True))
    add_zip(dest, manifest)
    data = ET.tostring(index, encoding="utf-8", xml_declaration=True)
    (output / "addons.xml").write_bytes(data)
    (output / "addons.xml.sha256").write_text(hashlib.sha256(data).hexdigest()+"\n", encoding="ascii")
    return dest

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("packages",nargs="+",type=Path)
    a=p.parse_args()
    print(build(a.packages,a.out))
