"""Build private full setup from an authorized .5 skin and publishable dependencies-only setup."""
from pathlib import Path
import argparse, hashlib, json, zipfile, xml.etree.ElementTree as ET
from installer import inspect_archive, digest, version_compare

HERE=Path(__file__).parent
SKIN='skin.aeonmq9.piers.mod'
VERSION='1.0.0'

def build_skin(source,out):
    with zipfile.ZipFile(source) as src,zipfile.ZipFile(out,'x') as dst:
        a=ET.fromstring(src.read(SKIN+'/addon.xml'))
        assert a.get('id')==SKIN and a.get('version')=='1.4.5+hades.5'
        a.set('version','1.4.5+hades.6')
        for info in src.infolist():
            if info.filename==SKIN+'/addon.xml':
                dst.writestr(info,ET.tostring(a,encoding='utf-8',xml_declaration=True))
            else:
                dst.writestr(info,src.read(info))
    return out

def build(online,out,skin=None):
    index={a.get('id'):a for a in ET.parse(online/'addons.xml').getroot()}
    system={'xbmc.python','xbmc.json','xbmc.addon','xbmc.gui','script.module.pil','kodi.resource'}
    if skin:
        with zipfile.ZipFile(skin) as z:index[SKIN]=ET.fromstring(z.read(SKIN+'/addon.xml'))
    root=index[SKIN if skin else 'script.hades.aeon.dependencies']
    order=[];seen=set();active=set()
    def visit(aid):
        if aid in system or aid in seen:return
        if aid in active:raise ValueError('cycle')
        active.add(aid);a=index[aid]
        for d in a.findall('requires/import'):
            if d.get('optional')=='true':continue
            dep=d.get('addon')
            if dep not in system and version_compare(index[dep].get('version'),d.get('version','0'))<0:raise ValueError(dep)
            visit(dep)
        active.remove(aid);seen.add(aid);order.append(aid)
    for d in root.findall('requires/import'):
        if d.get('optional')!='true':visit(d.get('addon'))
    if skin:order.append(SKIN)
    ident='script.hades.aeon.setup.full' if skin else 'script.hades.aeon.setup'
    addon=ET.Element('addon',{'id':ident,'version':VERSION,'name':'Hades – Aeon MQ9 '+('Full Setup' if skin else 'Dependency Setup'),'provider-name':'Hades Local'})
    req=ET.SubElement(addon,'requires');ET.SubElement(req,'import',{'addon':'xbmc.python','version':'3.0.0'})
    ext=ET.SubElement(addon,'extension',{'point':'xbmc.python.script','library':'default.py'});ET.SubElement(ext,'provides').text='executable'
    ET.SubElement(addon,'extension',{'point':'xbmc.service','library':'service.py'})
    meta=ET.SubElement(addon,'extension',{'point':'xbmc.addon.metadata'})
    ET.SubElement(meta,'summary',{'lang':'pl_PL'}).text='Instalacja offline Aeon MQ9 i zależności' if skin else 'Instalacja offline zależności Aeon MQ9'
    ET.SubElement(meta,'platform').text='linux'
    ET.SubElement(meta,'license').text='GPL-2.0-or-later'
    out.mkdir(parents=True,exist_ok=True)
    target=out/f'{ident}-{VERSION}.zip';records=[]
    with zipfile.ZipFile(target,'x',zipfile.ZIP_STORED) as z:
        z.writestr(ident+'/addon.xml',ET.tostring(addon,encoding='utf-8',xml_declaration=True))
        for filename in ('installer.py','default.py','service.py','README.md'):
            z.write(HERE/filename,ident+'/'+filename)
        for aid in order:
            ver=index[aid].get('version')
            p=skin if aid==SKIN else online/aid/f'{aid}-{ver}.zip'
            with zipfile.ZipFile(p) as inner:
                assert inner.testzip() is None
                r={'id':aid,'version':ver,'sha256':digest(p),'unpacked':sum(i.file_size for i in inner.infolist())}
            inspect_archive(p,r);records.append(r)
            z.write(p,ident+'/payload/'+p.name)
        z.writestr(ident+'/payload/lock.json',json.dumps(records,indent=2))
    with zipfile.ZipFile(target) as z:assert z.testzip() is None
    print(target,len(records),target.stat().st_size)
    return target
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--online',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--skin',type=Path);a=p.parse_args()
    skin=None
    if a.skin:
        a.out.mkdir(parents=True,exist_ok=True)
        skin=build_skin(a.skin,a.out/(SKIN+'-1.4.5+hades.6.zip'))
    build(a.online,a.out,skin)
