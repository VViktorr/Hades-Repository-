"""Conservative exact-version installer; no runtime GUI/input hooks."""
import base64
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import tempfile
import xml.etree.ElementTree as ET

def digest(data):
    return hashlib.sha256(data).hexdigest() if data is not None else None

def safe_path(root, name):
    rel=PurePosixPath(name)
    if rel.is_absolute() or '..' in rel.parts or not rel.parts: raise ValueError('Unsafe path')
    p=root
    for part in rel.parts:
        p=p/part
        if p.is_symlink(): raise ValueError('Symlink: '+name)
    return p

def read(path):
    return path.read_bytes() if path.exists() else None

def write(path, data):
    if data is None:
        if path.exists(): path.unlink()
        return
    if not path.parent.is_dir(): raise ValueError('Missing parent: '+str(path))
    mode=path.stat().st_mode & 0o777 if path.exists() else 0o644
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as out:
        tmp=Path(out.name)
        try:
            out.write(data); out.flush(); os.fsync(out.fileno())
            os.chmod(tmp,mode)
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
    try: os.replace(tmp,path)
    finally: tmp.unlink(missing_ok=True)

def plan(root, adapter):
    result=[]
    for name,spec in adapter['files'].items():
        p=safe_path(root,name); old=read(p)
        if digest(old)!=spec['before']: raise ValueError('Unknown or already modified file: '+name)
        lines=old.decode('utf-8').splitlines(keepends=True)
        for start,end,new in reversed(spec['edits']): lines[start:end]=[new]
        data=''.join(lines).encode('utf-8')
        if digest(data)!=spec['after']: raise ValueError('Bad adapter: '+name)
        ET.fromstring(data)
        result.append((name,old,data))
    for name,encoded in adapter['assets'].items():
        p=safe_path(root,name); old=read(p)
        data=base64.b64decode(encoded,validate=True)
        if old is not None and old!=data: raise ValueError('Existing incompatible asset: '+name)
        if old is None: result.append((name,None,data))
    return result

def backup_record(root, items):
    return {'root':str(root),'files':[{'name':name,'before':digest(old),'after':digest(new),
            'original':base64.b64encode(old).decode() if old is not None else None} for name,old,new in items]}

def apply(root, adapter, backup):
    items=plan(root,adapter)
    if backup.exists(): raise ValueError('Backup already exists; restore first')
    backup.parent.mkdir(parents=True,exist_ok=True)
    with backup.open('x',encoding='utf-8') as f:
        json.dump(backup_record(root,items),f);f.flush();os.fsync(f.fileno())
    done=[]
    try:
        # Put textures first, XML last.
        for name,old,new in sorted(items,key=lambda item:item[0].endswith('.xml')):
            p=safe_path(root,name)
            if read(p)!=old: raise ValueError('File changed during install: '+name)
            write(p,new);done.append((name,old,new))
    except BaseException:
        for name,old,new in reversed(done):
            p=safe_path(root,name)
            if read(p)==new: write(p,old)
        raise

def restore(root,backup):
    manifest=json.loads(backup.read_text(encoding='utf-8'))
    if manifest['root']!=str(root): raise ValueError('Skin path changed')
    items=[]
    for entry in manifest['files']:
        name=entry['name'];p=safe_path(root,name); current=read(p)
        old=base64.b64decode(entry['original'],validate=True) if entry['original'] is not None else None
        if digest(old)!=entry['before'] or digest(current) not in (entry['before'],entry['after']):
            raise ValueError('Skin changed after install; refusing to overwrite: '+name)
        items.append((p,old,current))
    done=[]
    try:
        for p,old,current in sorted(items,key=lambda item:not item[0].name.endswith('.xml')):
            if read(p)!=current: raise ValueError('File changed during restore')
            if current!=old: write(p,old);done.append((p,current,old))
    except BaseException:
        for p,current,old in reversed(done):
            if read(p)==old: write(p,current)
        raise
    backup.unlink()
