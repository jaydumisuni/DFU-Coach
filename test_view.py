import unittest
from pathlib import Path
from PIL import Image
from coach_state import Coach
import dfu_coach as c
try:
    from coach_ui import render
except ImportError:
    render=None
class ViewTests(unittest.TestCase):
    def setUp(self): self.assertIsNotNone(render,"native view renderer missing")
    def test_frames(self):
        s=Coach();s.observe([],None,1,1)
        a,targets=render(s.view(1),0)
        b,_=render(s.view(1),1)
        self.assertEqual(a.size,(596,413))
        self.assertNotEqual(a.tobytes(),b.tobytes())
        self.assertNotIn('start',targets)
        s.observe([c.Endpoint('a','Normal','iPhone')],'iPhone10,3',2,2)
        a,targets=render(s.view(2),0)
        self.assertIn('dfu',targets)
        self.assertIn('recovery',targets)
        self.assertNotIn('start',targets)
        self.assertIn('close',targets)
        self.assertNotIn('next',targets)
        s.start(2)
        a,targets=render(s.view(2),0)
        self.assertNotIn('next',targets)
        self.assertIn('reset',targets)
        s.observe([c.Endpoint('d','DFU','iPhone')],'iPhone10,3',3,3)
        s.observe([c.Endpoint('d','DFU','iPhone')],'iPhone10,3',4,4)
        self.assertNotIn('start',render(s.view(4),0)[1])
    def test_asset_dimensions_and_alpha(self):
        for n in ['face-id-phone.png','home-button-phone.png']:
            with Image.open(Path(__file__).parent/'assets'/n) as a:
                self.assertEqual(a.mode,'RGBA')
                self.assertEqual(a.getextrema()[3][0],0)
if __name__=='__main__': unittest.main()
