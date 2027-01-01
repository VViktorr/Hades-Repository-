"""Reproduce the Reloaded Hades port from an exact upstream revision.
Run from the Hades repository root: python skins/reloaded/build.py
"""
import argparse, hashlib, json, os, re, shutil, subprocess, tempfile, zipfile
from pathlib import Path, PurePosixPath
import xml.etree.ElementTree as ET
HERE=Path(__file__).resolve().parent
REPO=HERE.parent.parent
ID='skin.arctic.zephyr.mod'
VERSION='3.0.4+hades.1'
COMMIT='27b7bd7f31b8f111a8adfb21f9bbdce835ac3e51'
UPSTREAM='https://github.com/beatmasterRS/skin.arctic.zephyr.mod.git'
def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def build(source, dest):
    if subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip()!=COMMIT:
        raise ValueError('Unexpected upstream commit')
    assert ET.parse(source/'addon.xml').getroot().get('version')=='3.0.3'
    with tempfile.TemporaryDirectory() as work:
        root=Path(work)/ID
        shutil.copytree(source,root,ignore=shutil.ignore_patterns('.git','.github','.gitignore'))
        with zipfile.ZipFile(HERE/'overlay.zip') as archive:
            assert archive.testzip() is None
            manifest=json.loads(archive.read('HADES-overlay.json'))
            assert manifest['commit']==COMMIT
            for name in manifest['removed']:
                assert name.startswith('shortcuts/') and name.endswith('.xml') and '..' not in PurePosixPath(name).parts
                (root/name).unlink()
            for name in archive.namelist():
                if name=='HADES-overlay.json':continue
                path=PurePosixPath(name)
                assert not path.is_absolute() and '..' not in path.parts
                out=root/path
                out.parent.mkdir(parents=True,exist_ok=True)
                out.write_bytes(archive.read(name))
        a=ET.parse(root/'addon.xml').getroot()
        assert a.get('id')==ID and a.get('version')==VERSION
        assert a.find("requires/import[@addon='script.skinshortcuts']").get('version')=='3.0.6'
        assert (root/'shortcuts/menus.xml').is_file()
        for p in root.rglob('*.xml'):ET.parse(p)
        dest.parent.mkdir(parents=True,exist_ok=True)
        with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED,compresslevel=7) as z:
            for p in sorted(root.rglob('*')):
                if p.is_file():z.write(p,p.relative_to(root.parent).as_posix())
        with zipfile.ZipFile(dest) as z:
            assert z.testzip() is None
        return a
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path)
    parser.add_argument('--out',type=Path)
    args=parser.parse_args()
    dest=args.out or HERE/f'{ID}-{VERSION}.zip'
    if args.source:
        a=build(args.source,dest)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            src=Path(tmp)/'upstream'
            subprocess.run(['git','init',str(src)],check=True)
            subprocess.run(['git','-C',str(src),'remote','add','origin',UPSTREAM],check=True)
            subprocess.run(['git','-C',str(src),'fetch','--depth','1','origin',COMMIT],check=True)
            # Refuse unexpected media before checking out the source.
            names=subprocess.check_output(['git','-C',str(src),'ls-tree','-r','--name-only','FETCH_HEAD'],text=True).splitlines()
            if any(re.search(r'\.(wav|mp3|ogg|flac|m4a|mid|midi|opus|aac|wma)$',n,re.I) for n in names):raise ValueError('Unexpected audio asset')
            subprocess.run(['git','-C',str(src),'checkout','--detach','FETCH_HEAD'],check=True)
            a=build(src,dest)
    print(dest,digest(dest))
