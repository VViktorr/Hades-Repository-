"""One-shot offline Aeon setup. Only writes user addon directories, never Kodi's DB."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import tempfile
import time
import xml.etree.ElementTree as ET
import zipfile

ID = re.compile(r"[a-zA-Z0-9._-]+\Z")
VERSION = re.compile(r"[a-zA-Z0-9.+~_-]+\Z")

def version_compare(a, b):
    # Kodi uses Debian-style ordering for digit and non-digit segments.
    def key(c):
        return -1 if c == '~' else 0 if not c else ord(c) if c.isalpha() else ord(c)+256
    while a or b:
        while (a and not a[0].isdigit()) or (b and not b[0].isdigit()):
            x = a[0] if a and not a[0].isdigit() else ''
            y = b[0] if b and not b[0].isdigit() else ''
            if key(x)!=key(y): return (key(x)>key(y))-(key(x)<key(y))
            a=a[len(x):]; b=b[len(y):]
        x=re.match(r"\d*",a)[0]; y=re.match(r"\d*",b)[0]
        if int(x or 0)!=int(y or 0): return (int(x or 0)>int(y or 0))-(int(x or 0)<int(y or 0))
        a=a[len(x):]; b=b[len(y):]
    return 0

def digest(path):
    with path.open('rb') as f:
        h=hashlib.sha256()
        for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
    return h.hexdigest()

def manifest(path):
    root=ET.parse(path).getroot()
    if root.tag!='addon' or not ID.fullmatch(root.get('id','')) or not VERSION.fullmatch(root.get('version','')):
        raise ValueError('Nieprawidłowy manifest: '+str(path))
    return root

def satisfies(a, dep):
    # Kodi honors minimum version of provider as well as requested version.
    requested=dep.get('version','0')
    return version_compare(a.get('version'),requested)>=0 and version_compare(requested,(a.find('backwards-compatibility').get('abi','0') if a.find('backwards-compatibility') is not None else '0'))>=0

def load_installed(home,system):
    installed={}
    for root in (system,home):
        if not root.is_dir(): continue
        for p in root.iterdir():
            if p.is_symlink() or not (p/'addon.xml').is_file(): continue
            try:a=manifest(p/'addon.xml')
            except (ValueError,ET.ParseError,OSError):continue
            if a.get('id')!=p.name: continue
            prev=installed.get(p.name)
            if prev is None or version_compare(a.get('version'),prev[0].get('version'))>=0:
                installed[p.name]=(a,p)
    return installed

def inspect_archive(path,record):
    if digest(path)!=record['sha256']:raise ValueError('SHA256: '+path.name)
    ident=record['id']; seen=set();total=0
    with zipfile.ZipFile(path) as z:
        for i in z.infolist():
            p=PurePosixPath(i.filename)
            if (not p.parts or p.parts[0]!=ident or p.is_absolute() or '..' in p.parts or '\\' in i.filename
                or any(':' in k for k in p.parts) or stat.S_ISLNK(i.external_attr>>16) or i.filename in seen):
                raise ValueError('Niebezpieczny wpis ZIP: '+i.filename)
            seen.add(i.filename);total+=i.file_size
        a=ET.fromstring(z.read(ident+'/addon.xml'))
        if a.get('id')!=ident or a.get('version')!=record['version'] or total!=record['unpacked']:
            raise ValueError('Niezgodny manifest: '+ident)
    return a

def prepare(payload,home,system,progress=lambda *args:None):
    records=json.loads((payload/'lock.json').read_text(encoding='utf-8'))
    installed=load_installed(home,system); selected={}; changes=[]; all_ids=[]
    for i,r in enumerate(records):
        ident=r['id']
        if not ID.fullmatch(ident) or not VERSION.fullmatch(r['version']) or ident in selected:
            raise ValueError('Nieprawidłowy identyfikator w pakiecie')
        p=payload/(ident+'-'+r['version']+'.zip')
        progress(i,len(records),ident)
        a=inspect_archive(p,r)
        prev=installed.get(ident)
        dest=home/ident
        if prev and version_compare(prev[0].get('version'),a.get('version'))>=0:
            selected[ident]=prev[0]
        else:
            if dest.is_symlink() or (dest.exists() and (not dest.is_dir() or not prev or prev[1]!=dest)):
                raise ValueError('Nieznany katalog dodatku: '+str(dest))
            if prev and prev[1].parent==system:
                raise ValueError('Nie nadpisuje dodatku systemowego: '+ident)
            selected[ident]=a; changes.append((r,p))
        all_ids.append(ident)
    available={k:v[0] for k,v in installed.items()}
    available.update(selected)
    missing=[]
    for ident,a in selected.items():
        for dep in a.findall('requires/import'):
            if dep.get('optional')=='true':continue
            required=dep.get('addon'); provider=available.get(required)
            if provider is None or not satisfies(provider,dep):
                missing.append(f"{ident} → {required} {dep.get('version','')} (obecnie: {provider.get('version') if provider is not None else 'brak'})")
    if missing:raise ValueError('Niespełnione zależności:\n'+'\n'.join(missing))
    # Topological order, including preserved newer manifests.
    ordered=[]; seen=set(); active=set()
    def visit(ident):
        if ident in seen:return
        if ident in active:raise ValueError('Cykl zależności: '+ident)
        active.add(ident)
        for d in selected[ident].findall('requires/import'):
            i=d.get('addon')
            if i in selected and d.get('optional')!='true':visit(i)
        active.remove(ident);seen.add(ident);ordered.append(ident)
    for ident in all_ids:visit(ident)
    return changes,ordered

def write_json(path,value):
    temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
    os.replace(temp,path)

def commit(changes,ordered,home,profile,progress=lambda *args:None):
    # Backups outside addons: Kodi never sees old duplicate IDs.
    profile.mkdir(parents=True,exist_ok=True)
    job=Path(tempfile.mkdtemp(prefix='transaction-',dir=profile))
    stage=job/'stage';stage.mkdir();backup=job/'backup';backup.mkdir()
    required=sum(r['unpacked'] for r,_ in changes)
    if os.stat(home).st_dev!=os.stat(job).st_dev or shutil.disk_usage(home).free<required+64*1024*1024:
        shutil.rmtree(job);raise ValueError('Za mało miejsca lub katalog kopii jest na innym systemie plików.')
    journal={'ids':ordered,'job':str(job),'items':[],'phase':'staging','pid':os.getpid()}
    pending=profile/'pending.json'
    if pending.exists():shutil.rmtree(job);raise ValueError('Poprzednia instalacja oczekuje na dokończenie.')
    try:
        for n,(r,p) in enumerate(changes):
            progress(n,len(changes),r['id'])
            inspect_archive(p,r)
            with zipfile.ZipFile(p) as z:z.extractall(stage)
            if manifest(stage/r['id']/'addon.xml').get('version')!=r['version']:raise ValueError('Błąd ekstrakcji')
        journal['phase']='committing'
        for r,p in changes:
            ident=r['id'];journal['items'].append({'id':ident,'had_old':(home/ident).exists()})
        write_json(pending,journal)
        for item in journal['items']:
            ident=item['id'];dest=home/ident
            if dest.is_symlink():raise ValueError('Nie nadpisuję dowiązania: '+ident)
            if item['had_old']:os.replace(dest,backup/ident)
            os.replace(stage/ident,dest)
        journal['phase']='restart';write_json(pending,journal)
        return job
    except BaseException:
        rollback(home,profile)
        if not pending.exists():shutil.rmtree(job,ignore_errors=True)
        raise

def rollback(home,profile):
    pending=profile/'pending.json'
    if not pending.exists():return
    j=json.loads(pending.read_text())
    job=Path(j['job']).resolve()
    if job.parent!=profile.resolve() or not job.name.startswith('transaction-'):raise ValueError('Nieprawidłowa kopia transakcji')
    for item in reversed(j['items']):
        ident=item['id']
        if not ID.fullmatch(ident):raise ValueError('Nieprawidłowy identyfikator')
        dest=home/ident;old=job/'backup'/ident;staged=job/'stage'/ident
        if old.exists():
            if dest.exists():shutil.rmtree(dest)
            os.replace(old,dest)
        elif not item['had_old'] and not staged.exists() and dest.exists():
            shutil.rmtree(dest)
    pending.unlink()
