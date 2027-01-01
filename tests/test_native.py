import json
from pathlib import Path
import tempfile
import unittest
import sys
import xml.etree.ElementTree as ET
import subprocess
HERE=Path(__file__).resolve().parents[1]
ADDON=HERE/'addons/script.hades.osd' if (HERE/'addons/script.hades.osd').is_dir() else HERE/'script.hades.osd'
sys.path.insert(0,str(ADDON))
from native_patch import apply, restore, plan, digest
ADAPTERS=json.loads((ADDON/'resources/adapters.json').read_text())
KEYS={'skin.arctic.zephyr.icu':'icu','skin.arctic.zephyr.martian':'martian','skin.aeonmq9.piers.mod':'aeon'}
PATCHES={'icu':'arctic-icu.patch','martian':'arctic-martian.patch','aeon':'aeon-mq9.patch'}
def fixture(sid,root):
    adapter=ADAPTERS[sid];base=HERE/'baseline'/KEYS[sid]
    for path in [*adapter['files'],'addon.xml']:
        f=root/path;f.parent.mkdir(parents=True,exist_ok=True)
        f.write_bytes(subprocess.check_output(['git','-C',str(base),'show',':'+path]))
    (root/'media').mkdir()
    return adapter
@unittest.skipUnless((HERE/"baseline/icu/.git").is_dir(), "Run build_native.py with original skin sources for integration fixtures")
class Native(unittest.TestCase):
    def test_roundtrip(self):
        for sid in ADAPTERS:
            with self.subTest(skin=sid), tempfile.TemporaryDirectory() as t:
                root=Path(t)/'skin'; adapter=fixture(sid,root); backup=Path(t)/'backup.json'
                original={p:(root/p).read_bytes() for p in adapter['files']}
                apply(root,adapter,backup)
                for p,spec in adapter['files'].items(): self.assertEqual(digest((root/p).read_bytes()),spec['after'])
                for p in adapter['assets']: self.assertTrue((root/p).exists())
                restore(root,backup)
                self.assertFalse(backup.exists())
                for p,data in original.items(): self.assertEqual((root/p).read_bytes(),data)
                for p in adapter['assets']: self.assertFalse((root/p).exists())
    def test_unknown_refused(self):
        for sid in ADAPTERS:
            with self.subTest(skin=sid), tempfile.TemporaryDirectory() as t:
                root=Path(t)/'skin'; adapter=fixture(sid,root); backup=Path(t)/'backup.json'
                p=root/next(iter(adapter['files']));p.write_bytes(p.read_bytes()+b'\n')
                with self.assertRaises(ValueError): apply(root,adapter,backup)
                self.assertFalse(backup.exists())
    def test_restore_refuses_postinstall_edit(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)/'skin';adapter=fixture(next(iter(ADAPTERS)),root);backup=Path(t)/'backup.json'
            apply(root,adapter,backup);p=root/next(iter(adapter['files']));p.write_bytes(p.read_bytes()+b'\n')
            with self.assertRaises(ValueError):restore(root,backup)
            self.assertTrue(backup.exists())
    def test_git_patches_apply(self):
        for sid,key in KEYS.items():
            with self.subTest(skin=sid), tempfile.TemporaryDirectory() as t:
                root=Path(t);adapter=fixture(sid,root)
                subprocess.run(['git','apply','--check',str(HERE/'patches'/PATCHES[key])],cwd=root,check=True)
                subprocess.run(['git','apply',str(HERE/'patches'/PATCHES[key])],cwd=root,check=True)
                for p,spec in adapter['files'].items(): self.assertEqual(digest((root/p).read_bytes()),spec['after'])
    def test_native_groups(self):
        for sid,key in KEYS.items():
            if key=='aeon':
                root=ET.parse(HERE/'skins'/key/'xml/VideoOSD.xml').getroot()
                group=root.find(".//control[@id='1200']")
                items={i.find("param[@name='id']").get('value'):i for i in group.findall("include[@content='osd_controls']")}
                self.assertEqual(set(items),{'1201','1202','1203','1204','1205','1206','28701','28702'})
                self.assertEqual(items['28702'].find("param[@name='action2']").get('value'),'PlayerControl(HadesDVOutput)')
                self.assertEqual(items['28701'].find("param[@name='action2']").get('value'),'ActivateWindow(hadesplayerinfo)')
            else:
                root=ET.parse(HERE/'skins'/key/'1080i/Includes_OSD.xml').getroot()
                for num in (1,2,3):
                    g=root.find(f"include[@name='OSD{num}']/control/control[@id='{101 if num==3 else 100}']")
                    ctr=[c for c in g.findall('control') if c.get('id') in ('28701','28702')]
                    self.assertEqual(len(ctr),2 if num==2 else 1)
                    for c in ctr:self.assertEqual([x.text for x in c.findall('onclick')],['Dialog.Close(videoosd)','ActivateWindow(hadesplayerinfo)'])
        for key in KEYS.values():
            root=HERE/'skins'/key
            self.assertFalse(any(root.rglob('Includes_HadesOSD.xml')))
            osd=next(root.rglob('VideoOSD.xml'))
            self.assertNotIn('HadesOSDQuickControls',osd.read_text())
class Smoke(unittest.TestCase):
    def test_synthetic_roundtrip(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)/'skin';root.mkdir();p=root/'VideoOSD.xml'
            old=b'<window/>\n';new=b'<window><controls/></window>\n'
            p.write_bytes(old);backup=Path(t)/'backup.json'
            adapter={'files':{'VideoOSD.xml':{'before':digest(old),'after':digest(new),'edits':[[0,1,new.decode()]]}},'assets':{}}
            apply(root,adapter,backup)
            self.assertEqual(p.read_bytes(),new)
            restore(root,backup)
            self.assertEqual(p.read_bytes(),old)
if __name__=='__main__':unittest.main()
