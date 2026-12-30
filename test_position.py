import unittest
try:
 from coach_ui import centered_geometry
except ImportError: centered_geometry=None
class PositionTests(unittest.TestCase):
 def test_primary_workarea(self):
  self.assertIsNotNone(centered_geometry)
  self.assertEqual(centered_geometry((0,0,1920,1040),596,413),"596x413+662+313")
 def test_offset_workarea(self):
  self.assertIsNotNone(centered_geometry)
  self.assertEqual(centered_geometry((32,40,1280,720),596,413),"596x413+358+173")
 def test_small_area_does_not_go_negative(self):
  self.assertIsNotNone(centered_geometry)
  self.assertEqual(centered_geometry((0,0,500,400),596,413),"596x413+0+0")
if __name__=='__main__':unittest.main()
