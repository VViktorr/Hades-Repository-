import sys, types, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"script.hades.osd"))
for name in ("xbmc","xbmcgui","xbmcaddon"):
    sys.modules[name]=types.ModuleType(name)
from service import Gate
from common import busy_active
class TestGate(unittest.TestCase):
    def test_once_per_native_osd(self):
        g=Gate()
        self.assertIsNone(g.step(False,False,True,"1",False))
        self.assertEqual(g.step(True,True,True,"1",False),"notice")
        self.assertIsNone(g.step(True,True,True,"1",False))
        self.assertIsNone(g.step(True,False,True,"1",False))
        self.assertIsNone(g.step(True,True,True,"1",False))
        g.step(False,False,True,"1",False)
        self.assertEqual(g.step(True,True,True,"1",False),"notice")
    def test_optional_modal(self):
        g=Gate()
        self.assertIsNone(g.step(True,True,True,"0",False))
        self.assertIsNone(g.step(True,False,True,"2",False))
        self.assertIsNone(g.step(True,True,True,"2",True))
        self.assertIsNone(g.step(True,True,False,"2",False))
        self.assertEqual(g.step(True,True,True,"2",False),"panel")
        self.assertIsNone(g.step(True,True,True,"2",False))
    def test_stale_guard(self):
        self.assertFalse(busy_active(""))
        self.assertFalse(busy_active("bad"))
        self.assertFalse(busy_active("10"))
        import time
        self.assertTrue(busy_active(str(time.time())))
if __name__=="__main__":unittest.main()
