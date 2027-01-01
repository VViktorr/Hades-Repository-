import json,tempfile,unittest,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
from installer import *

class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.home=self.root/'home';self.home.mkdir()
        self.system=self.root/'system';self.system.mkdir()
        self.profile=self.root/'profile';self.profile.mkdir()
        self.payload=self.root/'payload';self.payload.mkdir()
        self.records=[]
    def tearDown(self):self.temp.cleanup()
    def xml(self,aid,ver,dep=None):
        a=ET.Element('addon',{'id':aid,'version':ver})
        if dep:
            req=ET.SubElement(a,'requires');ET.SubElement(req,'import',{'addon':dep,'version':'1.0'})
        return ET.tostring(a)
    def install(self,root,aid,ver):
        p=root/aid;p.mkdir();(p/'addon.xml').write_bytes(self.xml(aid,ver))
    def add(self,aid,ver,dep=None):
        p=self.payload/(aid+'-'+ver+'.zip')
        data=self.xml(aid,ver,dep)
        with zipfile.ZipFile(p,'w') as z:z.writestr(aid+'/addon.xml',data)
        self.records.append({'id':aid,'version':ver,'sha256':digest(p),'unpacked':len(data)})
        (self.payload/'lock.json').write_text(json.dumps(self.records))
    def test_versions(self):
        for a,b in [('1.5.3','1.2.0'),('1.4.5+hades.6','1.4.5+hades.5'),('1.30.7','1.30.6'),('1.10','1.9'),('1.0','1.0~beta')]:self.assertGreater(version_compare(a,b),0)
    def test_missing_system(self):
        self.add('script.foo','2.0','script.module.pil')
        with self.assertRaisesRegex(ValueError,'script.module.pil'):prepare(self.payload,self.home,self.system)
        self.assertEqual(list(self.home.iterdir()),[])
    def test_new_and_upgrade_preserve_newer_rollback(self):
        self.install(self.system,'script.module.pil','5.1')
        self.install(self.home,'script.newer','3.0')
        self.install(self.home,'script.old','1.0')
        self.add('script.newer','2.0')
        self.add('script.old','2.0','script.module.pil')
        self.add('script.fresh','2.0','script.old')
        changes,order=prepare(self.payload,self.home,self.system)
        self.assertEqual([x[0]['id'] for x in changes],['script.old','script.fresh'])
        self.assertEqual(order,['script.newer','script.old','script.fresh'])
        commit(changes,order,self.home,self.profile)
        self.assertEqual(manifest(self.home/'script.newer'/'addon.xml').get('version'),'3.0')
        self.assertEqual(manifest(self.home/'script.old'/'addon.xml').get('version'),'2.0')
        rollback(self.home,self.profile)
        self.assertEqual(manifest(self.home/'script.old'/'addon.xml').get('version'),'1.0')
        self.assertFalse((self.home/'script.fresh').exists())
    def test_corruption(self):
        self.add('script.foo','2.0')
        p=next(self.payload.glob('*.zip'));p.write_bytes(b'bad')
        with self.assertRaisesRegex(ValueError,'SHA256'):prepare(self.payload,self.home,self.system)
    def test_path_escape(self):
        self.add('script.foo','2.0')
        p=next(self.payload.glob('*.zip'))
        with zipfile.ZipFile(p,'a') as z:z.writestr('script.foo/../escape','x')
        self.records[0]['sha256']=digest(p)
        (self.payload/'lock.json').write_text(json.dumps(self.records))
        with self.assertRaisesRegex(ValueError,'Niebezpieczny'):prepare(self.payload,self.home,self.system)

if __name__=='__main__':unittest.main()
